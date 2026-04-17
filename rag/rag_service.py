import os
import re
from model.factory import chat_model
from rag.vector_store import VectorStoreService
from utils.prompt_loader import load_rag_prompt
from utils.paths import get_abs_path
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser

class RagSummarizeService:
    """
    总结服务类：用户提问，搜索参考资料，将提问和参考资料提交给模型，让模型总结回复
    """
    def __init__(self):
        self.vector_store = VectorStoreService()
        self.retriever = self.vector_store.get_retriever()
        self.prompt_text = load_rag_prompt()
        self.prompt_template = PromptTemplate.from_template(self.prompt_text)
        self.model = chat_model
        self.chain = self.init_chain()

    def init_chain(self):
        chain = self.prompt_template | self.model | StrOutputParser()
        return chain

    # 根据用户的输入，搜索参考资料，并将结果返回
    def retriever_docs(self, query: str):
        return self.retriever.invoke(query)

    # 获取检索命中文档的来源文件路径
    def get_doc_source_path(self, doc):
        source_path = doc.metadata.get("source_path") or doc.metadata.get("source")

        if not source_path:
            return ""

        return os.path.normpath(os.path.abspath(source_path))

    # 从来源文件或 chunk内容中提取文档标题
    def extract_doc_title(self, doc):
        if doc.metadata.get("source_title"):
            return doc.metadata["source_title"]

        source_path = self.get_doc_source_path(doc)
        text = doc.page_content

        if source_path and os.path.exists(source_path):
            try:
                with open(source_path, "r", encoding="utf-8") as f:
                    text = f.read()
            except Exception:
                text = doc.page_content

        for line in text.splitlines():
            line = line.strip()

            if not line:
                continue

            if line.startswith("#"):
                return line.lstrip("#").strip()

            return line[:80]

        if source_path:
            return os.path.basename(source_path)

        return "未命名参考资料"

    # 从来源文件或 chunk内容中提取外部链接
    def extract_doc_links(self, doc):
        source_path = self.get_doc_source_path(doc)
        text = doc.page_content

        if source_path and os.path.exists(source_path):
            try:
                with open(source_path, "r", encoding="utf-8") as f:
                    text = f.read()
            except Exception:
                text = doc.page_content

        raw_links = re.findall(r"https?://[^\s\]\)>）】》]+", text)
        clean_links = []

        for link in raw_links:
            link = link.rstrip(".,;，。；、")

            if link not in clean_links:
                clean_links.append(link)

        return clean_links

    # 格式化 RAG命中文档来源，附加到回答末尾
    def format_reference_sources(self, context_docs):
        source_items = []
        seen_sources = set()

        for doc in context_docs:
            source_path = self.get_doc_source_path(doc)
            source_key = source_path or self.extract_doc_title(doc)

            if source_key in seen_sources:
                continue

            seen_sources.add(source_key)

            title = self.extract_doc_title(doc)
            links = self.extract_doc_links(doc)

            if source_path and os.path.exists(source_path):
                local_source = os.path.relpath(source_path, get_abs_path(""))
            else:
                local_source = doc.metadata.get("source_name") or source_path or "未记录本地路径"

            source_items.append(
                {
                    "title": title,
                    "local_source": local_source,
                    "links": links
                }
            )

        if not source_items:
            return ""

        source_text = "【参考来源】\n"

        for index, item in enumerate(source_items, start=1):
            source_text += f"{index}. {item['title']}\n"
            source_text += f"   - 本地文档：{item['local_source']}\n"

            if item["links"]:
                links_text = "；".join(item["links"])
                source_text += f"   - 来源链接：{links_text}\n"
            else:
                source_text += "   - 来源链接：该命中文档未记录外部链接\n"

        return source_text.strip()

    # 总结回复
    def rag_summarize(self, query: str):
        context_docs = self.retriever_docs(query)

        context = ""     # 将回答拼接成字符串
        counter = 0
        for doc in context_docs:
            counter += 1
            context += f"【参考资料{counter}：】{doc.page_content}\n【参考元数据】：{doc.metadata}\n\n"

        answer = self.chain.invoke(
            {
                "input": query,
                "context": context
            }
        )

        reference_sources = self.format_reference_sources(context_docs)

        if reference_sources:
            return f"{answer}\n\n{reference_sources}"

        return answer

if __name__ == '__main__':
    rag_service = RagSummarizeService()
    print(rag_service.rag_summarize("波士顿的租金背景如何？"))
