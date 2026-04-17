from utils.paths import get_abs_path
from utils.logger_handler import logger
from utils.config_handler import prompts_conf

def load_system_prompt():
    # 拿到系统提示词的路径
    try:
        system_prompt_path = get_abs_path(prompts_conf['main_prompt_path'])
    except KeyError as e:
        logger.error(f"[加载系统提示词]在yaml配置项中缺少main_prompt_path")
        raise e
    # 开始读取系统提示词
    try:
        return open(system_prompt_path, 'r', encoding='utf-8').read()
    except Exception as e:
        logger.error(f"[加载系统提示词]解析提示词错误，错误信息为{str(e)}")
        raise e


def load_rag_prompt():
    # 拿到 rag提示词的路径
    try:
        system_prompt_path = get_abs_path(prompts_conf['rag_summarize_prompt_path'])
    except KeyError as e:
        logger.error(f"[加载rag提示词]在yaml配置项中缺少rag_summarize_prompt_path")
        raise e
    # 开始读取 rag提示词
    try:
        return open(system_prompt_path, 'r', encoding='utf-8').read()
    except Exception as e:
        logger.error(f"[加载rag提示词]解析提示词错误，错误信息为{str(e)}")
        raise e


def load_report_prompt():
    # 拿到 report提示词的路径
    try:
        system_prompt_path = get_abs_path(prompts_conf['report_prompt_path'])
    except KeyError as e:
        logger.error(f"[加载系统提示词]在yaml配置项中缺少report_prompt_path")
        raise e
    # 开始读取 report提示词
    try:
        return open(system_prompt_path, 'r', encoding='utf-8').read()
    except Exception as e:
        logger.error(f"[加载report提示词]解析提示词错误，错误信息为{str(e)}")
        raise e

if __name__ == '__main__':
    print(load_system_prompt())