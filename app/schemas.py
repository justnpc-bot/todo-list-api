import enum
import math
from typing import Generic, Self, TypeVar
from pydantic import BaseModel, ConfigDict, EmailStr, field_validator

T = TypeVar("T")

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()

class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    
    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()

class TokenPair(BaseModel):
    token: str
    refresh_token: str
    token_type: str = "bearer"

class RefreshRequest(BaseModel):
    refresh_token: str

class CreateTodo(BaseModel):
    title: str
    description: str
    completed: bool | None = None

class TodoCreated(BaseModel):
    id: int
    title: str
    description: str

class GetTodo(BaseModel):
    task_id: int
    title: str
    description: str
    completed: bool

    model_config = ConfigDict(from_attributes=True)

class PaginatedResponse(BaseModel, Generic[T]):
    data: list[T]
    total: int
    page: int
    limit: int
    pages: int

    @classmethod
    def create(
        cls,
        data: list[T],
        total: int,
        page: int,
        limit: int
    ) -> Self:
        pages = math.ceil(total / limit) if total > 0 else 0
        return cls(data=data, total=total, page=page, limit=limit, pages=pages)

class TaskSortField(str, enum.Enum):
    ID = "task_id"
    TITLE = "title"
    DESCRIPTION = "description"
    COMPLETED = "completed"

class SortOrder(str, enum.Enum):
    ASC = "asc"
    DESC = "desc"
