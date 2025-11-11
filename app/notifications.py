from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Dict
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

class NotificationManager:
    def __init__(self, db: Session):
        self.db = db
    
    def check_budget_alerts(self, category_budgets: Dict[str, float]) -> List[Dict]:
        """Проверяет превышение бюджетов по категориям"""
        from . import models
        from .analytics import FinancialAnalytics
        
        alerts = []
        analytics = FinancialAnalytics(self.db)
        category_data = analytics.get_category_analysis(30)  # За 30 дней
        
        for category, budget in category_budgets.items():
            if category in category_data:
                spent = category_data[category]['expenses']
                if spent > budget:
                    alerts.append({
                        'type': 'budget_exceeded',
                        'category': category,
                        'budget': budget,
                        'spent': spent,
                        'message': f'Превышен бюджет по категории "{category}": {spent:.2f} из {budget:.2f}'
                    })
                elif spent > budget * 0.8:  # 80% бюджета
                    alerts.append({
                        'type': 'budget_warning',
                        'category': category,
                        'budget': budget,
                        'spent': spent,
                        'message': f'Близко к превышению бюджета "{category}": {spent:.2f} из {budget:.2f}'
                    })
        
        return alerts
    
    def check_income_consistency(self) -> List[Dict]:
        """Проверяет стабильность доходов"""
        from . import models
        
        alerts = []
        
        # Проверяем, были ли доходы в этом месяце
        current_month = datetime.now().month
        current_year = datetime.now().year
        
        monthly_income = self.db.query(
            models.Transaction.amount
        ).filter(
            models.Transaction.type == 'income',
            models.Transaction.date >= datetime(current_year, current_month, 1)
        ).all()
        
        if not monthly_income:
            alerts.append({
                'type': 'no_income_this_month',
                'message': 'В этом месяце еще не было зафиксировано доходов'
            })
        
        # Сравниваем с предыдущим месяцем
        prev_month = current_month - 1 if current_month > 1 else 12
        prev_year = current_year if current_month > 1 else current_year - 1
        
        prev_month_income = self.db.query(
            func.sum(models.Transaction.amount)
        ).filter(
            models.Transaction.type == 'income',
            models.Transaction.date >= datetime(prev_year, prev_month, 1),
            models.Transaction.date < datetime(current_year, current_month, 1)
        ).scalar() or 0
        
        current_month_income = sum(item.amount for item in monthly_income)
        
        if prev_month_income > 0 and current_month_income < prev_month_income * 0.7:
            alerts.append({
                'type': 'income_decrease',
                'message': f'Доходы этого месяца на {(1 - current_month_income/prev_month_income)*100:.1f}% ниже прошлого месяца'
            })
        
        return alerts
    
    def get_weekly_summary(self) -> Dict:
        """Генерирует недельную сводку"""
        from .analytics import FinancialAnalytics
        
        analytics = FinancialAnalytics(self.db)
        week_ago = datetime.now() - timedelta(days=7)
        
        # Статистика за неделю
        weekly_stats = self.db.query(
            models.Transaction.type,
            func.sum(models.Transaction.amount).label('total'),
            func.count(models.Transaction.id).label('count')
        ).filter(
            models.Transaction.date >= week_ago
        ).group_by(models.Transaction.type).all()
        
        income = next((item for item in weekly_stats if item.type == 'income'), None)
        expenses = next((item for item in weekly_stats if item.type == 'expense'), None)
        
        # Самые крупные траты за неделю
        big_expenses = self.db.query(models.Transaction).filter(
            models.Transaction.type == 'expense',
            models.Transaction.date >= week_ago
        ).order_by(models.Transaction.amount.desc()).limit(3).all()
        
        return {
            'period': 'week',
            'income_total': float(income.total) if income else 0,
            'income_count': income.count if income else 0,
            'expenses_total': float(expenses.total) if expenses else 0,
            'expenses_count': expenses.count if expenses else 0,
            'big_expenses': [
                {
                    'category': exp.category,
                    'amount': float(exp.amount),
                    'description': exp.description
                }
                for exp in big_expenses
            ]
        }
    
    def generate_all_alerts(self, category_budgets: Dict[str, float] = None) -> List[Dict]:
        """Генерирует все активные уведомления"""
        alerts = []
        
        # Проверки бюджета
        if category_budgets:
            alerts.extend(self.check_budget_alerts(category_budgets))
        
        # Проверки доходов
        alerts.extend(self.check_income_consistency())
        
        # Финансовое здоровье
        from .analytics import FinancialAnalytics
        analytics = FinancialAnalytics(self.db)
        health_score = analytics.get_financial_health_score()
        
        if health_score['score'] < 5:
            alerts.append({
                'type': 'low_financial_health',
                'score': health_score['score'],
                'message': f'Низкий показатель финансового здоровья: {health_score["score"]:.1f}/10'
            })
        
        return alerts

class EmailNotifier:
    def __init__(self):
        self.smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', 587))
        self.email = os.getenv('NOTIFICATION_EMAIL')
        self.password = os.getenv('EMAIL_PASSWORD')
    
    def send_financial_report(self, to_email: str, report_data: Dict):
        """Отправляет финансовый отчет по email"""
        if not all([self.email, self.password, to_email]):
            return False
        
        try:
            msg = MIMEMultipart()
            msg['From'] = self.email
            msg['To'] = to_email
            msg['Subject'] = f"Финансовый отчет - {datetime.now().strftime('%d.%m.%Y')}"
            
            # Формируем HTML сообщение
            html = f"""
            <html>
            <body>
                <h2>💰 Ваш финансовый отчет</h2>
                <p>Период: {report_data.get('period', 'Не указан')}</p>
                
                <h3>📊 Основные показатели:</h3>
                <ul>
                    <li>Доходы: {report_data.get('income_total', 0):.2f} ₽</li>
                    <li>Расходы: {report_data.get('expenses_total', 0):.2f} ₽</li>
                    <li>Баланс: {report_data.get('balance', 0):.2f} ₽</li>
                </ul>
                
                <h3>🔔 Уведомления:</h3>
                <ul>
            """
            
            for alert in report_data.get('alerts', [])[:5]:  # Не более 5 уведомлений
                html += f'<li>{alert["message"]}</li>'
            
            html += """
                </ul>
                <br>
                <p><em>С уважением,<br>Ваш Finance Tracker</em></p>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html, 'html'))
            
            # Отправка
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email, self.password)
            server.send_message(msg)
            server.quit()
            
            return True
            
        except Exception as e:
            print(f"Error sending email: {e}")
            return False