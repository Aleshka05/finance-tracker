from fastapi import FastAPI, Depends, HTTPException, Request, BackgroundTasks
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session
from typing import List, Dict, Optional
import time
import os
from datetime import datetime, timedelta
import asyncio
from . import crud, models, schemas
from .database import SessionLocal, engine, get_db
from .ml_category import categorizer
from .analytics import FinancialAnalytics
from .notifications import NotificationManager, EmailNotifier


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
    
@app.get("/analytics/monthly-summary/")
def get_monthly_summary(
    year: Optional[int] = None,
    month: Optional[int] = None,
    db: Session = Depends(get_db)
):
    analytics = FinancialAnalytics(db)
    return analytics.get_monthly_summary(year, month)

@app.get("/analytics/category-analysis/")
def get_category_analysis(
    days: int = 30,
    db: Session = Depends(get_db)
):
    analytics = FinancialAnalytics(db)
    return analytics.get_category_analysis(days)

@app.get("/analytics/financial-health/")
def get_financial_health(db: Session = Depends(get_db)):
    analytics = FinancialAnalytics(db)
    return analytics.get_financial_health_score()

@app.get("/analytics/spending-trends/")
def get_spending_trends(
    period_days: int = 90,
    db: Session = Depends(get_db)
):
    analytics = FinancialAnalytics(db)
    return analytics.get_spending_trends(period_days)

# endpoints для уведомлений
@app.get("/notifications/")
def get_notifications(
    db: Session = Depends(get_db)
):
    notification_manager = NotificationManager(db)
    
    # Пример бюджетов (в реальном приложении это бы хранилось в БД)
    category_budgets = {
        'food': 15000.0,
        'transport': 5000.0,
        'entertainment': 3000.0,
        'utilities': 8000.0
    }
    
    alerts = notification_manager.generate_all_alerts(category_budgets)
    weekly_summary = notification_manager.get_weekly_summary()
    
    return {
        'alerts': alerts,
        'weekly_summary': weekly_summary,
        'total_alerts': len(alerts)
    }

@app.get("/notifications/weekly-report/")
def get_weekly_report(db: Session = Depends(get_db)):
    notification_manager = NotificationManager(db)
    return notification_manager.get_weekly_summary()

# endpoint для автоматической категоризации
@app.post("/transactions/predict-category/")
def predict_category(transaction_data: schemas.TransactionCreate):
    predicted_category = categorizer.predict_category(
        transaction_data.description or "",
        transaction_data.amount
    )
    
    return {
        "predicted_category": predicted_category,
        "confidence": "high"  # В реальной реализации можно возвращать уверенность модели
    }

# Фоновая задача для отправки еженедельных отчетов
async def send_weekly_reports():
    """Фоновая задача для отправки отчетов"""
    while True:
        try:
            # Проверяем, понедельник ли (день отправки отчетов)
            if datetime.now().weekday() == 0:  # 0 = понедельник
                db = SessionLocal()
                try:
                    notification_manager = NotificationManager(db)
                    email_notifier = EmailNotifier()
                    
                    # Получаем отчет за прошлую неделю
                    weekly_report = notification_manager.get_weekly_summary()
                    
                    # Добавляем уведомления
                    category_budgets = {'food': 15000, 'transport': 5000}  # Пример
                    alerts = notification_manager.generate_all_alerts(category_budgets)
                    weekly_report['alerts'] = alerts
                    
                    # Отправляем email (в реальном приложении email брался бы из настроек пользователя)
                    # email_notifier.send_financial_report("user@example.com", weekly_report)
                    
                    print("📧 Weekly report prepared for sending")
                    
                finally:
                    db.close()
            
            # Ждем 24 часа до следующей проверки
            await asyncio.sleep(24 * 60 * 60)
            
        except Exception as e:
            print(f"Error in weekly reports task: {e}")
            await asyncio.sleep(60 * 60)  # Ждем час при ошибке

# Запуск фоновой задачи при старте приложения
@app.on_event("startup")
async def startup_event():
    asyncio.create_task(send_weekly_reports())

# Новые схемы для аналитики
@app.get("/advanced-stats/")
def get_advanced_stats(db: Session = Depends(get_db)):
    """Расширенная статистика с использованием всех новых функций"""
    analytics = FinancialAnalytics(db)
    notification_manager = NotificationManager(db)
    
    monthly_summary = analytics.get_monthly_summary()
    financial_health = analytics.get_financial_health_score()
    spending_trends = analytics.get_spending_trends()
    category_analysis = analytics.get_category_analysis(30)
    
    category_budgets = {'food': 15000, 'transport': 5000}  # Пример
    alerts = notification_manager.generate_all_alerts(category_budgets)
    
    return {
        "monthly_summary": monthly_summary,
        "financial_health": financial_health,
        "spending_trends": spending_trends,
        "category_analysis": category_analysis,
        "active_alerts": alerts,
        "total_categories": len(category_analysis),
        "analysis_timestamp": datetime.now().isoformat()
    }
@app.get("/financial-health/advanced/")
def get_advanced_financial_health(db: Session = Depends(get_db)):
    """Расширенный анализ финансового здоровья"""
    from .analytics import FinancialAnalytics
    
    analytics = FinancialAnalytics(db)
    balance_data = crud.get_balance(db)
    current_balance = balance_data['current_balance']
    
    # Получаем исторические данные за последние 6 месяцев
    historical_data = []
    for i in range(6):
        year = datetime.now().year
        month = datetime.now().month - i
        if month <= 0:
            year -= 1
            month += 12
        
        try:
            monthly_data = analytics.get_monthly_summary(year, month)
            historical_data.append({
                'income': monthly_data['income'],
                'expenses': monthly_data['expenses']
            })
        except:
            # Если данных за месяц нет, пропускаем
            continue
    
    historical_data.reverse()
    
    # Получаем оценку финансового здоровья
    health_data = analytics.get_financial_health_score()
    
    return {
        "current_balance": current_balance,
        "health_score": health_data,
        "interpretation": interpret_health_score(health_data['score']),
        "historical_months": len(historical_data)
    }

def interpret_health_score(score: float) -> str:
    """Интерпретирует оценку финансового здоровья"""
    if score >= 8:
        return "Отличное финансовое здоровье! 🎉"
    elif score >= 6:
        return "Хорошие финансовые показатели 👍"
    elif score >= 4:
        return "Стабильное положение, есть куда расти 💪"
    else:
        return "Требуется внимание к финансам ⚠️"