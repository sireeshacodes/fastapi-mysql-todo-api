import os
import urllib.parse
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel

# --- 1. DATABASE CONFIGURATION (DOCKER-READY) ---
# os.getenv checks the environment. In Docker, it will find 'db'.
# Locally, it will default to 'localhost'.
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PASSWORD = os.getenv("DB_PASSWORD", "Siri@Assu@2002")
encoded_password = urllib.parse.quote_plus(DB_PASSWORD)

URL_DATABASE = f"mysql+pymysql://root:{encoded_password}@{DB_HOST}:3306/todo_db"

engine = create_engine(URL_DATABASE)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- 2. DATABASE MODEL ---
class Todo(Base):
    __tablename__ = 'todos'
    id = Column(Integer, primary_key=True, index=True)
    task = Column(String(100))
    completed = Column(Boolean, default=False)

Base.metadata.create_all(bind=engine)

# --- 3. PYDANTIC SCHEMA ---
class TodoSchema(BaseModel):
    task: str
    completed: bool

    class Config:
        from_attributes = True

app = FastAPI(title="MySQL Todo API (Dockerized)")

# --- 4. DATABASE DEPENDENCY ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- 5. API ROUTES (CRUD LOGIC) ---

@app.get("/todos")
def get_todos(db: Session = Depends(get_db)):
    return db.query(Todo).all()

@app.post("/todos")
def create_todo(todo: TodoSchema, db: Session = Depends(get_db)):
    new_todo = Todo(task=todo.task, completed=todo.completed)
    db.add(new_todo)
    db.commit()
    db.refresh(new_todo)
    return new_todo

@app.put("/todos/{todo_id}")
def update_todo(todo_id: int, updated_todo: TodoSchema, db: Session = Depends(get_db)):
    db_todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not db_todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    db_todo.task = updated_todo.task
    db_todo.completed = updated_todo.completed
    db.commit()
    db.refresh(db_todo)
    return db_todo

@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    db_todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not db_todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    db.delete(db_todo)
    db.commit()
    return {"message": f"Deleted todo {todo_id}"}