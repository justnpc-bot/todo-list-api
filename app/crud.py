from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models import User, Task

class DuplicateRecordError(Exception):
    pass

def add_user(
    session: Session,
    name: str,
    email: str,
    password: str
) -> User:
    user = User(name=name, email=email, password=password)
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise DuplicateRecordError(f"Email: {email} is already registered")
    session.refresh(user)
    return user

def add_task(
    session: Session,
    title: str,
    description: str,
    user_id: int,
    completed: bool = False
) -> Task:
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

def list_tasks_by_user(session: Session, user_id: int) -> list[Task]:
    stmt = select(Task).where(Task.user_id == user_id)
    return list(session.scalars(stmt).all())
