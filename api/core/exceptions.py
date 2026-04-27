class ServiceError(Exception):
    """业务层异常，统一交给 FastAPI 异常处理器转换为 JSON。"""

    def __init__(self, error_code: str, error_message: str, status_code: int = 500):
        self.error_code = error_code
        self.error_message = error_message
        self.status_code = status_code
        super().__init__(error_message)
