import urllib.parse
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel

# 1. DATABASE CONFIGURATION
# This handles the '@' symbols in your password: Siri@Assu@2002
raw_password = "Siri@Assu@2002"
encoded_password = urllib.parse.quote_plus(raw_password)

# We use the encoded password in the connection string
URL_DATABASE = f"mysql+pymysql://root:{encoded_password}@localhost:3306/todo_db"

engine = create_engine(URL_DATABASE)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 2. DATABASE MODEL (The Table in MySQL)
class Todo(Base):
    __tablename__ = 'todos'
    id = Column(Integer, primary_key=True, index=True)
    task = Column(String(100))
    completed = Column(Boolean, default=False)

# This line creates the 'todos' table in your MySQL 'todo_db' automatically
Base.metadata.create_all(bind=engine)

# 3. PYDANTIC SCHEMA (For API Data)
class TodoSchema(BaseModel):
    task: str
    completed: bool

    class Config:
        from_attributes = True

app = FastAPI(title="MySQL Todo API")

# 4. DATABASE DEPENDENCY
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 5. API ROUTES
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

@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    db_todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not db_todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    db.delete(db_todo)
    db.commit()
    return {"message": f"Deleted todo {todo_id}"}


@app.put("/todos/{todo_id}")
def update_todo(todo_id: int, updated_todo: TodoSchema, db: Session = Depends(get_db)):
    db_todo = db.query(Todo).filter(Todo.id == todo_id).first()
    if not db_todo:
        raise HTTPException(status_code=404, detail="Todo not found")

    # Update the fields
    db_todo.task = updated_todo.task
    db_todo.completed = updated_todo.completed

    db.commit()
    db.refresh(db_todo)
    return db_todo