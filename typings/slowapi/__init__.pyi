from collections.abc import Callable
from typing import Any, ParamSpec, TypeVar
from starlette.requests import Request
from starlette.responses import Response
from slowapi.errors import RateLimitExceeded

__all__ = [
    "Limiter",
    "_rate_limit_exceeded_handler",
]

P = ParamSpec("P")
R = TypeVar("R")

class Limiter:
    def __init__(
        self,
        key_func: Callable[..., str],
        default_limits: list[str | Callable[..., str]] = ...,
        application_limits: list[str | Callable[..., str]] = ...,
        headers_enabled: bool = ...,
        strategy: str | None = ...,
        storage_uri: str | None = ...,
        storage_options: dict[str, Any] = ...,
        auto_check: bool = ...,
        swallow_errors: bool = ...,
        in_memory_fallback: list[str] = ...,
        in_memory_fallback_enabled: bool = ...,
        retry_after: str | None = ...,
        key_prefix: str = ...,
        enabled: bool = ...,
    ) -> None: ...

    def limit(
        self,
        limit_value: str | Callable[..., str],
        key_func: Callable[..., str] | None = ...,
        per_method: bool = ...,
        methods: list[str] | None = ...,
        error_message: str | Callable[..., str] | None = ...,
        exempt_when: Callable[..., bool] | None = ...,
        cost: int | Callable[..., int] = ...,
        override_defaults: bool = ...,
    ) -> Callable[[Callable[P, R]], Callable[P, R]]: ...

    def shared_limit(
        self,
        limit_value: str | Callable[..., str],
        scope: str | Callable[..., str],
        key_func: Callable[..., str] | None = ...,
        error_message: str | Callable[..., str] | None = ...,
        exempt_when: Callable[..., bool] | None = ...,
        cost: int | Callable[..., int] = ...,
        override_defaults: bool = ...,
    ) -> Callable[[Callable[P, R]], Callable[P, R]]: ...

    def exempt(self, obj: Callable[P, R]) -> Callable[P, R]: ...

def _rate_limit_exceeded_handler(
    request: Request, exc: RateLimitExceeded
) -> Response: ...
