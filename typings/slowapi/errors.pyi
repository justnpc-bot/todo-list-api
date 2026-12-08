from fastapi import HTTPException

class RateLimitExceeded(HTTPException):
    detail: str
    def __init__(self, limit: object) -> None: ...
