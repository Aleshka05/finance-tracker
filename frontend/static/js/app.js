class FinanceTracker {
    constructor() {
        this.baseUrl = '';
        this.init();
    }

    init() {
        this.loadTransactions();
        this.loadBalance();
        this.setupEventListeners();
    }

    setupEventListeners() {
        document.getElementById('transactionForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.addTransaction();
        });
    }

    async addTransaction() {
        const form = document.getElementById('transactionForm');
        const formData = new FormData(form);
        
        const transaction = {
            amount: parseFloat(formData.get('amount')),
            category: formData.get('category'),
            description: formData.get('description'),
            type: formData.get('type')
        };

        try {
            const response = await fetch('/transactions/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(transaction)
            });

            if (response.ok) {
                form.reset();
                this.loadTransactions();
                this.loadBalance();
                this.showNotification('Операция добавлена успешно!', 'success');
            } else {
                throw new Error('Ошибка при добавлении операции');
            }
        } catch (error) {
            this.showNotification('Ошибка при добавлении операции', 'error');
            console.error('Error:', error);
        }
    }

    async loadTransactions() {
        try {
            const response = await fetch('/transactions/');
            const transactions = await response.json();
            this.renderTransactions(transactions);
        } catch (error) {
            console.error('Error loading transactions:', error);
        }
    }

    async loadBalance() {
        try {
            const response = await fetch('/balance/');
            const balance = await response.json();
            this.renderBalance(balance);
        } catch (error) {
            console.error('Error loading balance:', error);
        }
    }

    renderTransactions(transactions) {
        const table = document.getElementById('transactionsTable');
        table.innerHTML = '';

        if (transactions.length === 0) {
            table.innerHTML = `
                <tr>
                    <td colspan="5" class="py-4 px-4 text-center text-gray-500">
                        Нет операций
                    </td>
                </tr>
            `;
            return;
        }

        transactions.forEach(transaction => {
            const row = document.createElement('tr');
            row.className = 'border-b border-gray-100 hover:bg-gray-50';
            
            const date = new Date(transaction.date).toLocaleDateString('ru-RU');
            const amountClass = transaction.type === 'income' ? 'text-green-600' : 'text-red-600';
            const amountSign = transaction.type === 'income' ? '+' : '-';
            const typeBadge = transaction.type === 'income' 
                ? '<span class="bg-green-100 text-green-800 text-xs px-2 py-1 rounded">Доход</span>'
                : '<span class="bg-red-100 text-red-800 text-xs px-2 py-1 rounded">Расход</span>';

            row.innerHTML = `
                <td class="py-3 px-4">${date}</td>
                <td class="py-3 px-4">${typeBadge}</td>
                <td class="py-3 px-4 font-medium">${transaction.category}</td>
                <td class="py-3 px-4 text-gray-600">${transaction.description || '-'}</td>
                <td class="py-3 px-4 text-right font-medium ${amountClass}">
                    ${amountSign}${Math.abs(transaction.amount).toFixed(2)} ₽
                </td>
            `;
            
            table.appendChild(row);
        });
    }

    renderBalance(balance) {
        document.getElementById('totalIncome').textContent = `${balance.total_income.toFixed(2)} ₽`;
        document.getElementById('totalExpenses').textContent = `${balance.total_expenses.toFixed(2)} ₽`;
        
        const balanceElement = document.getElementById('currentBalance');
        balanceElement.textContent = `${balance.current_balance.toFixed(2)} ₽`;
        
        // Добавляем цвет для баланса
        if (balance.current_balance > 0) {
            balanceElement.className = 'text-2xl font-bold text-green-600';
        } else if (balance.current_balance < 0) {
            balanceElement.className = 'text-2xl font-bold text-red-600';
        } else {
            balanceElement.className = 'text-2xl font-bold text-gray-800';
        }
    }

    showNotification(message, type) {
        // Создаем уведомление
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 p-4 rounded-lg shadow-lg text-white ${
            type === 'success' ? 'bg-green-500' : 'bg-red-500'
        } transform translate-x-full transition-transform duration-300`;
        notification.innerHTML = `
            <div class="flex items-center">
                <i class="fas ${type === 'success' ? 'fa-check' : 'fa-exclamation-triangle'} mr-2"></i>
                ${message}
            </div>
        `;
        
        document.body.appendChild(notification);
        
        // Показываем уведомление
        setTimeout(() => {
            notification.classList.remove('translate-x-full');
        }, 100);
        
        // Убираем уведомление через 3 секунды
        setTimeout(() => {
            notification.classList.add('translate-x-full');
            setTimeout(() => {
                document.body.removeChild(notification);
            }, 300);
        }, 3000);
    }
}

// Инициализация приложения
document.addEventListener('DOMContentLoaded', () => {
    new FinanceTracker();
});