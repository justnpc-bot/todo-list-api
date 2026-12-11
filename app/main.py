from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.security import OAuth2PasswordBearer #, OAuth2PasswordRequestForm

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.models import User
import app.crud as crud
import app.schemas as schemas
import app.security as security

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Todo List API")

limiter = Limiter(key_func=get_remote_address)
async def rate_limit_exceeded_handler(
    request: Request,
    exc: Exception
) -> Response:
    if isinstance(exc, RateLimitExceeded):
        return _rate_limit_exceeded_handler(request, exc)
    raise exc

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_user(
        token: Annotated[str, Depends(oauth2_scheme)],
        db: Annotated[Session, Depends(get_db)]
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"}
    )
    user_id = security.decode_access_token(token)
    if user_id is None:
        raise credentials_exception
    user = db.get(User, int(user_id)) 
    if user is None:
        raise credentials_exception
    return user

@app.post("/register", response_model=schemas.TokenPair, status_code=201)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    try:
        new_user = crud.add_user(
            session=db,
            user_data=user
        )
    except crud.DuplicateRecordError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )

    access_token = security.create_access_token(subject=str(new_user.user_id))
    refresh_token = crud.save_refresh_token(db, user_id=new_user.user_id)
    return schemas.TokenPair(
        token=access_token,
        refresh_token=refresh_token
    )

@app.post("/login", response_model=schemas.TokenPair)
@limiter.limit("5/minute")
def login(
    request: Request,
    form_data: schemas.LoginRequest,
    db: Annotated[Session, Depends(get_db)]
):
    user = crud.authenticate_user(
        db,
        email=form_data.email,
        plain_password=form_data.password
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    access_token = security.create_access_token(subject=str(user.user_id))
    refresh_token = crud.save_refresh_token(db, user_id=user.user_id)
    return schemas.TokenPair(
        token=access_token,
        refresh_token=refresh_token
    )

@app.post("/refresh", response_model=schemas.TokenPair)
def refresh_tokens(
    payload: schemas.RefreshRequest,
    db: Annotated[Session, Depends(get_db)]
):
    result = crud.rotate_refresh_token(db, payload.refresh_token)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )

    user_id, new_refresh_token = result
    new_access_token = security.create_access_token(subject=str(user_id))
    return schemas.TokenPair(
        token=new_access_token,
        refresh_token=new_refresh_token
    )

@app.post("/logout", status_code=204)
def logout(
    payload: schemas.RefreshRequest,
    db: Annotated[Session, Depends(get_db)]
):
    crud.revoke_refresh_token(db, payload.refresh_token)

@app.post("/todos", response_model=schemas.TodoCreated, status_code=201)
def create_todo(
    payload: schemas.CreateTodo,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    try:
        task=crud.add_task(
            session=db,
            user_id=current_user.user_id,
            title=payload.title,
            description=payload.description,
            completed=(payload.completed or False)
        )
    except crud.InvalidFieldException as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(e)
        )

    return schemas.TodoCreated(
        id=task.task_id,
        title=task.title,
        description=task.description
    )

@app.get("/todos", response_model=schemas.PaginatedResponse[schemas.GetTodo])
def list_todos(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    search: Annotated[str | None, Query()] = None,
    completed: Annotated[bool | None, Query()] = None,
    page: int = Query(default=1, gt=0),
    limit: int = Query(default=10, gt=0),
    sort_by: Annotated[schemas.TaskSortField, Query()] = schemas.TaskSortField.ID,
    order: Annotated[schemas.SortOrder, Query()] = schemas.SortOrder.ASC
):
    items, total = crud.get_task(
        session=db,
        user_id=current_user.user_id,
        page=page,
        size=limit,
        completed=completed,
        search=search,
        sort_by=sort_by,
        order=order
    )
    return schemas.PaginatedResponse[schemas.GetTodo].create(
        data=[schemas.GetTodo(
            task_id=task.task_id,
            title=task.title,
            description=task.description,
            completed=task.completed
        ) for task in items],
        total=total,
        page=page,
        limit=limit
    )

@app.put("/todos/{task_id}", response_model=schemas.TodoCreated)
def update_todo(
    payload: schemas.CreateTodo,
    task_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    try:
        task = crud.update_task(
            session=db,
            user_id=current_user.user_id,
            task_id=task_id,
            new_title=payload.title,
            new_description=payload.description
        )
    except crud.DataNotFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        ) 

    except crud.ForbiddenAccess as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    return schemas.TodoCreated(
        id=task.task_id,
        title=task.title,
        description=task.description
    )

@app.delete("/todos/{task_id}", status_code=204)
def delete_todo(
    task_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    try:
        crud.delete_task(
            session=db,
            user_id=current_user.user_id,
            task_id=task_id
        )
    except crud.DataNotFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        ) 
    
    except crud.ForbiddenAccess as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )    
