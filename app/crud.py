from sqlalchemy.orm import Session
from sqlalchemy import func
from . import models, schemas

def create_transaction(db: Session, transaction: schemas.TransactionCreate):
    db_transaction = models.Transaction(
        amount=transaction.amount,
        category=transaction.category,
        description=transaction.description,
        type=transaction.type
    )
    db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction

def get_transactions(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Transaction).order_by(models.Transaction.date.desc()).offset(skip).limit(limit).all()

def get_balance(db: Session):
    income = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.type == 'income'
    ).scalar() or 0.0
    
    expenses = db.query(func.sum(models.Transaction.amount)).filter(
        models.Transaction.type == 'expense'
    ).scalar() or 0.0
    
    return {
        'total_income': income,
        'total_expenses': expenses,
        'current_balance': income - expenses
    }