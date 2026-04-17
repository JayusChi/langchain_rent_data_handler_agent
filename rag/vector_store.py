import hashlib
import os
from langchain_chroma import Chroma
from langchain_core.documents import Document
from utils.config_handler import chroma_conf
from utils.file_handler import get_file_md5_hex, listdir_with_allowed_type, txt_loader, csv_loader, markdown_loader, pdf_loader
from utils.logger_handler import logger
from utils.paths import get_abs_path
from langchain_text_splitters import RecursiveCharacterTextSplitter
from model.factory import embedding_model

class VectorStoreService:
    def __init__(self):
        self.vector_store = Chroma(
            collection_name = chroma_conf['collection_name'],
            embedding_function = embedding_model,
            persist_directory = get_abs_path(chroma_conf['persist_directory'])
        )
        self.spliter = RecursiveCharacterTextSplitter(
            chunk_size = chroma_conf['chunk_size'],
            chunk_overlap = chroma_conf['chunk_overlap'],
            separators = chroma_conf['separators'],
            length_function = len
        )

    # 向量检索器
    def get_retriever(self):
        return self.vector_store.as_retriever(search_kwargs={"k": chroma_conf['k']})

    # 统一处理来源文件路径，避免同一个文件因为斜杠或相对路径不同被当成多个来源
    def normalize_source_path(self, source_path: str):
        return os.path.normpath(os.path.abspath(source_path))

    # 获取 md5索引文件路径
    def get_md5_store_path(self):
        return get_abs_path(chroma_conf['md5_hex_store'])

    # 读取 md5索引
    def load_md5_registry(self):
        """
        新版 md5索引格式为：文件绝对路径 + 制表符 + md5
        例如：
        D:\\project\\rag\\docs\\README.md    3c9de...

        旧版 md5.txt 中只有 md5值，没有文件路径。
        这里会兼容读取旧格式，但旧格式无法判断哪个文件发生了变化，
        因此只用于识别历史文件，不再作为跳过加载的依据。
        """
        md5_store_path = self.get_md5_store_path()

        if not os.path.exists(md5_store_path):
            open(md5_store_path, 'w', encoding='utf-8').close()
            return {}, set()

        registry = {}
        legacy_md5_set = set()

        with open(md5_store_path, 'r', encoding='utf-8') as f:
            for line in f.readlines():
                line = line.strip()

                if not line:
                    continue

                if "\t" in line:
                    source_path, md5_hex = line.split("\t", 1)
                    registry[self.normalize_source_path(source_path)] = md5_hex.strip()
                else:
                    legacy_md5_set.add(line)

        return registry, legacy_md5_set

    # 保存 md5索引
    def save_md5_registry(self, registry: dict[str, str]):
        """
        保存新版 md5索引。
        注意：这里会把旧版“只有 md5值”的格式升级为“文件路径 + md5”的格式。
        这样后续才能判断某个具体文件是否发生变化，并删除对应旧 chunk。
        """
        md5_store_path = self.get_md5_store_path()

        with open(md5_store_path, 'w', encoding='utf-8') as f:
            for source_path, md5_hex in sorted(registry.items()):
                f.write(f"{source_path}\t{md5_hex}\n")

    # 构造同一个来源路径的不同写法，用于兼容历史向量库中的 source 元数据
    def get_source_path_variants(self, source_path: str):
        normalized_path = self.normalize_source_path(source_path)
        return tuple({
            source_path,
            normalized_path,
            normalized_path.replace("\\", "/"),
            source_path.replace("\\", "/"),
        })

    # 根据来源文件路径删除向量库中的旧 chunk
    def delete_documents_by_source(self, source_path: str):
        """
        Chroma 支持按 ids 删除，不同版本对复杂 where 条件支持不完全一致。
        因此这里先用 source_path/source 等元数据查出 ids，再统一删除。

        兼容两类元数据：
        1. 新版写入的 source_path
        2. TextLoader/CSVLoader 历史写入的 source
        """
        ids_to_delete = set()

        for path_variant in self.get_source_path_variants(source_path):
            for metadata_key in ("source_path", "source"):
                try:
                    result = self.vector_store.get(where={metadata_key: path_variant})
                    ids_to_delete.update(result.get("ids", []))
                except Exception as e:
                    logger.warning(f"[刷新向量库]按 {metadata_key}={path_variant} 查询旧chunk失败：{str(e)}")

        if not ids_to_delete:
            return 0

        self.vector_store.delete(ids=list(ids_to_delete))
        logger.info(f"[刷新向量库]{source_path} 删除旧chunk数量：{len(ids_to_delete)}")
        return len(ids_to_delete)

    # 从文档内容中提取一个可读标题，供 RAG回答展示来源使用
    def extract_document_title(self, documents: list[Document], source_path: str):
        for document in documents:
            for line in document.page_content.splitlines():
                line = line.strip()
                if not line:
                    continue

                if line.startswith("#"):
                    return line.lstrip("#").strip()

                return line[:80]

        return os.path.basename(source_path)

    # 给切分后的 chunk 写入来源元数据，方便后续引用来源和刷新删除
    def enrich_split_documents_metadata(self, split_documents: list[Document], source_path: str, md5_hex: str, source_title: str):
        normalized_path = self.normalize_source_path(source_path)
        relative_source_path = os.path.relpath(normalized_path, get_abs_path(""))

        for index, document in enumerate(split_documents):
            document.metadata["source_path"] = normalized_path
            document.metadata["source_name"] = relative_source_path
            document.metadata["source_md5"] = md5_hex
            document.metadata["source_title"] = source_title
            document.metadata["chunk_index"] = index

        return split_documents

    # 为 chunk 构造稳定 id，避免同一个文件反复加载时产生无法追踪的随机 id
    def build_document_ids(self, source_path: str, md5_hex: str, split_documents: list[Document]):
        normalized_path = self.normalize_source_path(source_path)
        source_hash = hashlib.md5(normalized_path.encode("utf-8")).hexdigest()
        return [
            f"{source_hash}_{md5_hex}_{index}"
            for index, _ in enumerate(split_documents)
        ]

    def load_document(self):
        """
        从 rag/docs文件夹内导入文件到向量库中用于 rag检索
        并计算文件的 md5值做去重
        :return:
        """

        # 根据文件类型，获取文件的内容，转为 Document对象
        def get_file_documents(read_path: str):
            if read_path.endswith("txt"):
                return txt_loader(read_path)

            if read_path.endswith("csv"):
                return csv_loader(read_path)

            if read_path.endswith("md"):
                return markdown_loader(read_path)

            if read_path.endswith("pdf"):
                return pdf_loader(read_path)

            return []

        md5_registry, legacy_md5_set = self.load_md5_registry()
        current_source_paths = set()
        registry_changed = False

        # 获取支持解析的文件列表
        allowed_files_path = listdir_with_allowed_type(
            get_abs_path(chroma_conf['data_path']),
            tuple(chroma_conf['allow_knowledge_file_type'])
        )

        # 开始解析文件并存入向量库中
        for path in allowed_files_path:
            normalized_path = self.normalize_source_path(path)
            current_source_paths.add(normalized_path)

            # 获取文件的 md5值
            md5_hex = get_file_md5_hex(path)

            if not md5_hex:
                logger.warning(f"[加载向量库]{path}无法计算md5，跳过")
                continue

            # 新版判断逻辑：
            # 同一个文件路径 + md5都一致时，说明文件没有变化，可以跳过。
            # 如果文件路径存在但 md5变化，说明文件更新了，需要先删除旧 chunk再重建。
            # 如果只有旧版 md5记录但没有文件路径，也重新加载一次，以便补齐 source_path/source_title等元数据。
            if md5_registry.get(normalized_path) == md5_hex:
                logger.info(f"[加载向量库]{path}内容未变化，跳过")
                continue

            try:
                # 文件发生变化或首次建立新版索引时，先删除同来源旧 chunk，避免向量库累积脏数据。
                self.delete_documents_by_source(path)

                # 检查确定不存在后，将文件转为 Document对象
                documents: list[Document] = get_file_documents(path)

                if not documents:
                    logger.warning(f"[加载向量库]{path}没有有效的文本，跳过")
                    continue

                # 转为 Document对象后，开始文本切割
                split_documents = self.spliter.split_documents(documents)

                if not split_documents:
                    logger.warning(f"[加载向量库]{path}切割文本后没有有效的文本，跳过")
                    continue

                source_title = self.extract_document_title(documents, path)
                split_documents = self.enrich_split_documents_metadata(split_documents, path, md5_hex, source_title)
                document_ids = self.build_document_ids(path, md5_hex, split_documents)

                # 切割完成后存入向量库
                self.vector_store.add_documents(split_documents, ids=document_ids)

                # 记录已经处理过的 文件路径 + md5
                md5_registry[normalized_path] = md5_hex
                registry_changed = True

                logger.info(f"[加载向量库]{path}加载成功")

            except Exception as e:
                # exc_info=True表示会记录详细的报错堆栈，为False则只记录错误信息
                logger.error(f"[加载向量库]{path}加载失败，错误信息为{str(e)}", exc_info=True)
                continue

        # 如果 md5索引中记录的文件已经不在知识库目录中，也删除对应向量库内容。
        # 这样可以避免删除本地文档后，旧知识仍然被 RAG 检索到。
        for source_path in list(md5_registry.keys()):
            if source_path not in current_source_paths:
                self.delete_documents_by_source(source_path)
                del md5_registry[source_path]
                registry_changed = True

        if registry_changed or legacy_md5_set:
            self.save_md5_registry(md5_registry)
            logger.info("[加载向量库]md5索引已更新为 文件路径 + md5 格式")

# 执行文件导入向量库
if __name__ == '__main__':
    vs = VectorStoreService()
    vs.load_document()
