from fastapi import HTTPException, status

class AppException(HTTPException):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        super().__init__(status_code=status_code, detail={"code": code, "message": message})

class Unauthorized(AppException):
    def __init__(self, message: str = "请先登录"):
        super().__init__("UNAUTHORIZED", message, status.HTTP_401_UNAUTHORIZED)

class TokenExpired(AppException):
    def __init__(self):
        super().__init__("TOKEN_EXPIRED", "登录已过期，请重新登录", status.HTTP_401_UNAUTHORIZED)

class Forbidden(AppException):
    def __init__(self, message: str = "无权限访问该资源"):
        super().__init__("FORBIDDEN", message, status.HTTP_403_FORBIDDEN)

class NotFound(AppException):
    def __init__(self, message: str = "资源不存在"):
        super().__init__("NOT_FOUND", message, status.HTTP_404_NOT_FOUND)

class Conflict(AppException):
    def __init__(self, message: str):
        super().__init__("CONFLICT", message, status.HTTP_409_CONFLICT)

class RateLimited(AppException):
    def __init__(self, message: str = "请求过于频繁，请稍后再试"):
        super().__init__("RATE_LIMITED", message, status.HTTP_429_TOO_MANY_REQUESTS)
