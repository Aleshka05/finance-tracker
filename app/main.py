from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from typing import List
import time
import os

from . import crud, models, schemas
from .database import SessionLocal, engine, get_db

# Ждем пока база данных станет доступна
def wait_for_db():
    max_retries = 5
    retry_delay = 2
    
    for attempt in range(max_retries):
        try:
            # Пробуем подключиться к базе
            db = SessionLocal()
            db.execute("SELECT 1")
            db.close()
            print("✅ Database connection successful!")
            return True
        except Exception as e:
            print(f"⚠️ Database connection failed (attempt {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
    
    print("❌ Could not connect to database after multiple attempts")
    return False

# Ждем подключения к БД перед созданием таблиц
if wait_for_db():
    models.Base.metadata.create_all(bind=engine)
else:
    print("Skipping table creation due to database connection issues")

app = FastAPI(title="Finance Tracker", version="1.0.0")

# Исправляем пути к статическим файлам
current_dir = os.path.dirname(os.path.abspath(__file__))
frontend_dir = os.path.join(current_dir, "..", "frontend")

static_dir = os.path.join(frontend_dir, "static")
templates_dir = os.path.join(frontend_dir, "templates")

print(f"Static directory: {static_dir}")
print(f"Templates directory: {templates_dir}")

# Проверяем существование директорий
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")
else:
    print(f"Warning: Static directory not found: {static_dir}")

if os.path.exists(templates_dir):
    templates = Jinja2Templates(directory=templates_dir)
else:
    print(f"Warning: Templates directory not found: {templates_dir}")

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/transactions/", response_model=schemas.Transaction)
def create_transaction(transaction: schemas.TransactionCreate, db: Session = Depends(get_db)):
    return crud.create_transaction(db=db, transaction=transaction)

@app.get("/transactions/", response_model=List[schemas.Transaction])
def read_transactions(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_transactions(db=db, skip=skip, limit=limit)

@app.get("/balance/", response_model=schemas.BalanceResponse)
def read_balance(db: Session = Depends(get_db)):
    return crud.get_balance(db=db)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)