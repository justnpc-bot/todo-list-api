from datetime import datetime, timezone
from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models import User, RefreshToken, Task
from app.schemas import UserCreate, TaskSortField, SortOrder
from app.security import hash_password, verify_password
import app.security as security

SORT_COLUMNS = {
    TaskSortField.ID: Task.task_id,
    TaskSortField.TITLE: Task.title,
    TaskSortField.DESCRIPTION: Task.description,
    TaskSortField.COMPLETED: Task.completed
}

class DuplicateRecordError(Exception):
    pass

class InvalidFieldException(Exception):
    pass

class DataNotFound(Exception):
    pass

class ForbiddenAccess(Exception):
    pass

def add_user(
    session: Session,
    user_data: UserCreate
) -> User:
    user = User(
        name=user_data.name,
        email=user_data.email,
        hashed_password=hash_password(user_data.password)
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise DuplicateRecordError(f"Email: {user_data.email} is already registered")
    session.refresh(user)
    return user

def authenticate_user(
    session: Session,
    email: str,
    plain_password: str
) -> User | None:
    normalized_email = email.strip().lower()
    stmt = select(User).where(User.email == normalized_email)
    user = session.scalars(stmt).one_or_none()

    if not user or not verify_password(plain_password, user.hashed_password):
        return None
    return user

def save_refresh_token(
        session: Session,
        user_id: int
) -> str:
    raw_token, hashed_token, expires_at = security.create_refresh_token()
    db_token = RefreshToken(
        token_hash=hashed_token,
        expires_at=expires_at,
        user_id=user_id
    )
    session.add(db_token)
    session.commit()
    return raw_token

def rotate_refresh_token(
    session: Session,
    raw_token: str
) -> tuple[int, str] | None:
    hashed = security.hash_refresh_token(raw_token)
    stmt = select(RefreshToken).where(RefreshToken.token_hash == hashed)
    db_token = session.scalar(stmt)

    if not db_token:
        return None
    now = datetime.now(timezone.utc)
    expired = db_token.expires_at.replace(tzinfo=timezone.utc) < now
    if db_token.revoked or expired:
        return None

    db_token.revoked = True
    new_raw_token, new_hashed, new_expires = security.create_refresh_token()
    new_db_token = RefreshToken(
        token_hash=new_hashed,
        expires_at=new_expires,
        user_id=db_token.user_id
    )
    session.add(new_db_token)
    session.commit()
    return (db_token.user_id, new_raw_token)

def revoke_refresh_token(
    session: Session,
    raw_token: str
) -> None:
    hashed = security.hash_refresh_token(raw_token)
    stmt = select(RefreshToken).where(RefreshToken.token_hash == hashed)
    db_token = session.scalar(stmt)
    if db_token:
        db_token.revoked = True
        session.commit()

def add_task(
    session: Session,
    user_id: int,
    title: str,
    description: str,
    completed: bool = False
) -> Task:
    if not title.strip() and description.strip():
        raise InvalidFieldException("Empty title or description")
    task = Task(
        title=title,
        description=description,
        user_id=user_id,
        completed=completed
    )
    session.add(task)
    session.commit()
    session.refresh(task)
    return task

def get_task(
    session: Session,
    user_id: int,
    page: int = 1,
    size: int = 10,
    completed: bool | None = None,
    search: str | None = None,
    sort_by: TaskSortField = TaskSortField.ID,
    order: SortOrder = SortOrder.ASC
) -> tuple[list[Task], int]:
    query = select(Task).where(Task.user_id == user_id)
    if search is not None:
        query = query.where(
            or_(
                Task.title.ilike(f"%{search}%"),
                Task.description.ilike(f"%{search}%")
            )
        )
    if completed is not None:
        query = query.where(Task.completed == completed)

    count_stmt = select(func.count()).select_from(query.subquery())
    total = session.scalar(count_stmt) or 0

    column = SORT_COLUMNS[sort_by]
    order_clause = desc(column) if order == SortOrder.DESC else asc(column)
    query = query.order_by(order_clause, Task.task_id.asc())

    offset = (page - 1) * size
    items_stmt = query.order_by(Task.task_id).offset(offset).limit(size)
    items = list(session.scalars(items_stmt).all())

    return (items, total)

def update_task(
    session: Session,
    user_id: int,
    task_id: int,
    new_title: str,
    new_description: str
) -> Task:
    stmt = select(Task).where(Task.task_id == task_id)
    task = session.scalar(stmt)
    if task == None:
        raise DataNotFound(f"there is no task assosiated with id: {task_id}")
    if task.user_id != user_id:
        raise ForbiddenAccess("user don't have authorization to update this data")
    task.title = new_title
    task.description = new_description
    session.commit()
    return task

def delete_task(
    session: Session,
    user_id: int,
    task_id: int,
) -> None:
    task = session.get(Task, task_id)
    if task is None:
        raise DataNotFound(f"there is no task assosiated with id: {task_id}")
    if task.user_id != user_id:
        raise ForbiddenAccess("user don't have authorization to update this data")

    session.delete(task)
    session.commit()
