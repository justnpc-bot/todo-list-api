from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session
from app.database import Base, SessionLocal, engine
import app.crud as crud
import app.schemas as schemas

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Todo List API")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/register", status_code=201)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    try:
        crud.add_user(
            session=db,
            name=user.name,
            email=user.email,
            password=user.password
        )
    except crud.DuplicateRecordError as e:
        raise HTTPException(status_code=409, detail=str(e))

    token: str = "SECRET-TOKEN"
    refresh_token: str = "ANOTHER-SECRET-TOKEN"
    return {
        "token": token,
        "refresh_token": refresh_token
    }
