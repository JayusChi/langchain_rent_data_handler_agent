"""
为整个工程提供统一的绝对路径
"""
import os
import streamlit

def get_project_root() -> str:
    """
    获取项目根目录
    :return: 项目根目录
    """
    current_file = os.path.abspath(__file__)      # 获取当前文件的绝对路径
    current_dir = os.path.dirname(current_file)   # 获取当前文件的上一级目录，即utils目录
    project_root = os.path.dirname(current_dir)   # 获取当前文件的上一级目录，即项目根目录·

    return project_root

def get_abs_path(relative_path: str) -> str:
    """
    获取绝对路径
    :param relative_path: 相对路径
    :return: 绝对路径
    """
    project_root = get_project_root()
    return os.path.join(project_root, relative_path)

