import os, hashlib
from langchain_core.documents import Document
from langchain_community.document_loaders import CSVLoader, PyPDFLoader, TextLoader
from utils.logger_handler import logger

def get_file_md5_hex(filepath: str):                  # 获取文件的md5的十六进制字符串
    """
    计算文件的MD5哈希值，返回十六进制字符串
    :param filepath: 文件的绝对/相对路径
    :return: 成功返回32位MD5十六进制字符串，失败返回None
    """

    # 1. 校验文件是否存在
    if not os.path.exists(filepath):
        logger.error(f"[md5计算]文件{filepath}不存在")

    # 2. 校验文件是否是文件
    if not os.path.isfile(filepath):
        logger.error(f"[md5计算]文件{filepath}不是文件")

    # 3. 初始化MD5对象
    md5_obj = hashlib.md5()

    # 4. 分片读取大文件（避免一次性加载占满内存）
    chunk_size = 4096       # 4KB分片
    try:
        with open(filepath, "rb") as f:
            chunk = f.read(chunk_size)
            while chunk:
                md5_obj.update(chunk)
                chunk = f.read(chunk_size)

            # 5. 获取十六进制字符串（32位小写）
            md5_hex = md5_obj.hexdigest()
            return md5_hex

    except Exception as e:
        logger.error(f"[md5计算]文件{filepath}计算md5失败，错误信息为{str(e)}")
        return None

# 返回文件夹内的文件列表（允许的文件后缀）
def listdir_with_allowed_type(path: str, allowed_type: tuple[str]):
    files = []

    if not os.path.isdir(path):
        logger.error(f"[返回文件夹内的文件列表]{path}不是文件夹")
        return tuple(files)

    allowed_suffixes = tuple(
        suffix.lower() if suffix.startswith(".") else f".{suffix.lower()}"
        for suffix in allowed_type
    )

    for root, _, filenames in os.walk(path):
        for filename in filenames:
            if filename.lower().endswith(allowed_suffixes):
                files.append(os.path.join(root, filename))

    return tuple(files)

def csv_loader(filepath: str, source_column=None, encoding='utf-8', csv_args=None) -> list[Document]:
    loader = CSVLoader(
        filepath,
        source_column=source_column,
        encoding=encoding,
        csv_args=csv_args,
    )
    return loader.load()

def pdf_loader(filepath: str, password: str = None) -> list[Document]:           # 加载pdf文件
    return PyPDFLoader(filepath, password).load()

def txt_loader(filepath: str) -> list[Document]:                        # 加载txt文件
    return TextLoader(filepath, encoding="utf-8").load()

def markdown_loader(filepath: str) -> list[Document]:                   # 加载markdown文件
    return TextLoader(filepath, encoding="utf-8").load()


