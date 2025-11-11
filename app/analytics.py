from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import defaultdict
import statistics

class FinancialAnalytics:
    def __init__(self, db: Session):
        self.db = db
    
    def get_monthly_summary(self, year: int = None, month: int = None) -> Dict:
        """Получает месячную сводку"""
        from . import models
        
        if year is None:
            year = datetime.now().year
        if month is None:
            month = datetime.now().month
        
        # Доходы и расходы за месяц
        monthly_data = self.db.query(
            models.Transaction.type,
            func.sum(models.Transaction.amount).label('total')
        ).filter(
            extract('year', models.Transaction.date) == year,
            extract('month', models.Transaction.date) == month
        ).group_by(models.Transaction.type).all()
        
        income = next((item.total for item in monthly_data if item.type == 'income'), 0.0)
        expenses = next((item.total for item in monthly_data if item.type == 'expense'), 0.0)
        
        # Топ категории расходов
        top_expenses = self.db.query(
            models.Transaction.category,
            func.sum(models.Transaction.amount).label('total')
        ).filter(
            extract('year', models.Transaction.date) == year,
            extract('month', models.Transaction.date) == month,
            models.Transaction.type == 'expense'
        ).group_by(models.Transaction.category).order_by(func.sum(models.Transaction.amount).desc()).limit(5).all()
        
        return {
            'period': f'{year}-{month:02d}',
            'income': float(income),
            'expenses': float(expenses),
            'balance': float(income - expenses),
            'top_expense_categories': [
                {'category': item.category, 'amount': float(item.total)}
                for item in top_expenses
            ]
        }
    
    def get_category_analysis(self, days: int = 30) -> Dict:
        """Анализ по категориям за указанный период"""
        from . import models
        
        start_date = datetime.now() - timedelta(days=days)
        
        category_data = self.db.query(
            models.Transaction.category,
            models.Transaction.type,
            func.sum(models.Transaction.amount).label('total'),
            func.count(models.Transaction.id).label('count')
        ).filter(
            models.Transaction.date >= start_date
        ).group_by(
            models.Transaction.category, 
            models.Transaction.type
        ).all()
        
        result = defaultdict(lambda: {'income': 0.0, 'expenses': 0.0, 'count': 0})
        
        for item in category_data:
            if item.type == 'income':
                result[item.category]['income'] = float(item.total)
            else:
                result[item.category]['expenses'] = float(item.total)
            result[item.category]['count'] = item.count
        
        return dict(result)
    
    def get_financial_health_score(self) -> Dict:
        """Рассчитывает оценку финансового здоровья"""
        from . import models
        
        # Данные за последние 3 месяца
        three_months_ago = datetime.now() - timedelta(days=90)
        
        monthly_totals = self.db.query(
            extract('year', models.Transaction.date).label('year'),
            extract('month', models.Transaction.date).label('month'),
            models.Transaction.type,
            func.sum(models.Transaction.amount).label('total')
        ).filter(
            models.Transaction.date >= three_months_ago
        ).group_by(
            'year', 'month', models.Transaction.type
        ).all()
        
        # Анализ стабильности доходов
        monthly_income = [
            float(item.total) for item in monthly_totals 
            if item.type == 'income'
        ]
        
        income_stability = self._calculate_stability_score(monthly_income)
        
        # Анализ соотношения доходов/расходов
        monthly_balances = []
        for month_data in self._group_by_month(monthly_totals):
            income = month_data.get('income', 0)
            expenses = month_data.get('expense', 0)
            if income > 0:
                monthly_balances.append((income - expenses) / income)
        
        savings_ratio_score = statistics.mean(monthly_balances) if monthly_balances else 0
        
        # Общая оценка
        total_score = (income_stability * 0.4 + savings_ratio_score * 0.6) * 10
        
        return {
            'score': min(10, max(0, total_score)),
            'income_stability': income_stability,
            'savings_ratio': savings_ratio_score,
            'recommendations': self._generate_recommendations(total_score)
        }
    
    def _calculate_stability_score(self, values: List[float]) -> float:
        """Рассчитывает оценку стабильности"""
        if len(values) < 2:
            return 0.5
        
        mean_val = statistics.mean(values)
        if mean_val == 0:
            return 0
        
        cv = statistics.stdev(values) / mean_val  # Коэффициент вариации
        return max(0, 1 - cv)  # Чем меньше вариация, тем выше оценка
    
    def _group_by_month(self, data) -> List[Dict]:
        """Группирует данные по месяцам"""
        grouped = defaultdict(dict)
        for item in data:
            key = f"{item.year}-{item.month}"
            grouped[key][item.type] = float(item.total)
        return list(grouped.values())
    
    def _generate_recommendations(self, score: float) -> List[str]:
        """Генерирует рекомендации на основе оценки"""
        recommendations = []
        
        if score < 4:
            recommendations.extend([
                "💡 Создайте резервный фонд на 3-6 месяцев расходов",
                "📊 Ведите детальный учет всех расходов",
                "🎯 Установите реалистичный бюджет"
            ])
        elif score < 7:
            recommendations.extend([
                "💰 Рассмотрите возможности увеличения доходов",
                "📈 Диверсифицируйте источники доходов",
                "🔄 Оптимизируйте регулярные расходы"
            ])
        else:
            recommendations.extend([
                "🎉 Отличные финансовые показатели!",
                "🏦 Рассмотрите инвестиционные возможности",
                "🚀 Продолжайте в том же духе!"
            ])
        
        return recommendations

    def get_spending_trends(self, period_days: int = 90) -> Dict:
        """Анализ трендов расходов"""
        from . import models
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=period_days)
        
        # Ежедневные расходы
        daily_expenses = self.db.query(
            func.date(models.Transaction.date).label('date'),
            func.sum(models.Transaction.amount).label('total')
        ).filter(
            models.Transaction.date.between(start_date, end_date),
            models.Transaction.type == 'expense'
        ).group_by(func.date(models.Transaction.date)).all()
        
        # Анализ тренда (простая линейная регрессия)
        dates = [item.date for item in daily_expenses]
        amounts = [float(item.total) for item in daily_expenses]
        
        trend = self._calculate_trend(dates, amounts) if len(amounts) > 1 else 0
        
        return {
            'period_days': period_days,
            'total_expenses': sum(amounts),
            'average_daily': statistics.mean(amounts) if amounts else 0,
            'trend_direction': 'up' if trend > 0.1 else 'down' if trend < -0.1 else 'stable',
            'trend_strength': abs(trend)
        }
    
    def _calculate_trend(self, dates: List, amounts: List[float]) -> float:
        """Простой расчет тренда"""
        try:
            # Преобразуем даты в числовой формат (дни от первой даты)
            days_from_start = [(date - dates[0]).days for date in dates]
            
            # Простая линейная регрессия
            n = len(days_from_start)
            sum_x = sum(days_from_start)
            sum_y = sum(amounts)
            sum_xy = sum(x * y for x, y in zip(days_from_start, amounts))
            sum_x2 = sum(x * x for x in days_from_start)
            
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
            
            # Нормализуем наклон для лучшей интерпретации
            avg_amount = sum_y / n
            return slope / avg_amount if avg_amount != 0 else 0
            
        except:
            return 0