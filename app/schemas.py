from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class TransactionBase(BaseModel):
    amount: float
    category: str
    description: Optional[str] = None
    type: str

class TransactionCreate(TransactionBase):
    pass

class Transaction(TransactionBase):
    id: int
    date: datetime
    
    class Config:
        from_attributes = True

class BalanceResponse(BaseModel):
    total_income: float
    total_expenses: float
    current_balance: float