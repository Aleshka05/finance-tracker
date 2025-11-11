class FinanceTracker {
    constructor() {
        this.baseUrl = '';
        this.currentTab = 'transactions';
        this.init();
    }

    init() {
        this.loadTransactions();
        this.loadBalance();
        this.loadNotifications();
        this.setupEventListeners();
        
        // Загружаем данные для активной вкладки
        this.loadTabData();
        
        // Автообновление каждые 30 секунд
        setInterval(() => {
            this.loadTransactions();
            this.loadBalance();
            this.loadNotifications();
        }, 30000);
    }

    setupEventListeners() {
        const form = document.getElementById('transactionForm');
        if (form) {
            form.addEventListener('submit', (e) => {
                e.preventDefault();
                this.addTransaction();
            });
        }

        // Обработчики вкладок
        document.getElementById('transactionsTab').addEventListener('click', () => this.switchTab('transactions'));
        document.getElementById('analyticsTab').addEventListener('click', () => this.switchTab('analytics'));
        document.getElementById('healthTab').addEventListener('click', () => this.switchTab('health'));

        // Кнопка предсказания категории
        document.getElementById('predictCategoryBtn').addEventListener('click', () => this.predictCategory());
        
        // Автопредсказание при вводе описания
        document.querySelector('input[name="description"]').addEventListener('input', (e) => {
            if (e.target.value.length > 3) {
                this.debouncedPredictCategory();
            }
        });
    }

    debouncedPredictCategory = this.debounce(() => {
        this.predictCategory();
    }, 500);

    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    switchTab(tabName) {
        // Скрываем все вкладки
        document.querySelectorAll('.tab-content').forEach(tab => {
            tab.classList.add('hidden');
            tab.classList.remove('active');
        });
        
        // Убираем активный класс со всех кнопок вкладок
        document.querySelectorAll('.tab-button').forEach(button => {
            button.classList.remove('active', 'border-finance-blue', 'text-finance-blue');
            button.classList.add('border-transparent', 'text-gray-500');
        });

        // Показываем выбранную вкладку
        document.getElementById(`${tabName}Content`).classList.remove('hidden');
        document.getElementById(`${tabName}Content`).classList.add('active');
        
        // Активируем кнопку вкладки
        document.getElementById(`${tabName}Tab`).classList.add('active', 'border-finance-blue', 'text-finance-blue');
        document.getElementById(`${tabName}Tab`).classList.remove('border-transparent', 'text-gray-500');

        this.currentTab = tabName;
        this.loadTabData();
    }

    loadTabData() {
        switch (this.currentTab) {
            case 'analytics':
                this.loadMonthlySummary();
                this.loadCategoryAnalysis();
                this.loadSpendingTrends();
                break;
            case 'health':
                this.loadFinancialHealth();
                break;
        }
    }

    async predictCategory() {
        const description = document.querySelector('input[name="description"]').value;
        const amount = document.querySelector('input[name="amount"]').value;
        const type = document.querySelector('select[name="type"]').value;

        if (!description) {
            this.showNotification('Введите описание для предсказания категории', 'warning');
            return;
        }

        const predictButton = document.getElementById('predictCategoryBtn');
        const originalHtml = predictButton.innerHTML;
        
        predictButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
        predictButton.disabled = true;

        try {
            const transactionData = {
                description: description,
                amount: type === 'income' ? Math.abs(amount) : -Math.abs(amount),
                type: type,
                category: '' // Будет предсказано
            };

            const response = await fetch('/transactions/predict-category/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(transactionData)
            });

            if (response.ok) {
                const result = await response.json();
                
                // Показываем AI подсказку
                document.getElementById('aiSuggestionBadge').classList.remove('hidden');
                document.getElementById('categoryInput').value = result.predicted_category;
                
                // Показываем дополнительные предложения
                await this.showCategorySuggestions(description);
                
            } else {
                throw new Error('Ошибка предсказания категории');
            }
        } catch (error) {
            console.error('Error predicting category:', error);
            this.showNotification('Ошибка предсказания категории', 'error');
        } finally {
            predictButton.innerHTML = originalHtml;
            predictButton.disabled = false;
        }
    }

    async showCategorySuggestions(description) {
        try {
            // Здесь можно добавить запрос для получения дополнительных предложений
            // Пока используем статический список на основе предсказанной категории
            const category = document.getElementById('categoryInput').value;
            const suggestions = this.getCategorySuggestions(category);
            
            const container = document.getElementById('categorySuggestions');
            const suggestedCategories = document.getElementById('suggestedCategories');
            
            suggestedCategories.innerHTML = '';
            
            suggestions.forEach(suggestion => {
                const button = document.createElement('button');
                button.type = 'button';
                button.className = 'bg-gray-100 hover:bg-gray-200 text-gray-800 text-sm px-3 py-1 rounded-lg transition duration-200';
                button.textContent = suggestion;
                button.addEventListener('click', () => {
                    document.getElementById('categoryInput').value = suggestion;
                    container.classList.add('hidden');
                });
                suggestedCategories.appendChild(button);
            });
            
            container.classList.remove('hidden');
        } catch (error) {
            console.error('Error loading suggestions:', error);
        }
    }

    getCategorySuggestions(mainCategory) {
        const suggestionsMap = {
            'food': ['Продукты', 'Ресторан', 'Кафе', 'Фастфуд', 'Обед'],
            'transport': ['Такси', 'Общественный транспорт', 'Бензин', 'Парковка', 'Ремонт авто'],
            'utilities': ['Электричество', 'Вода', 'Газ', 'Интернет', 'Мобильная связь'],
            'health': ['Аптека', 'Врач', 'Стоматолог', 'Страховка', 'Спортзал'],
            'shopping': ['Одежда', 'Электроника', 'Онлайн-покупки', 'Супермаркет', 'Подарки'],
            'entertainment': ['Кино', 'Театр', 'Концерт', 'Отдых', 'Хобби'],
            'salary': ['Зарплата', 'Аванс', 'Премия', 'Фриланс', 'Инвестиции']
        };
        
        return suggestionsMap[mainCategory] || ['Основные', 'Разное', 'Другое'];
    }

    async loadNotifications() {
        try {
            const response = await fetch('/notifications/');
            if (!response.ok) throw new Error('Network response was not ok');
            
            const data = await response.json();
            this.renderNotifications(data);
        } catch (error) {
            console.error('Error loading notifications:', error);
        }
    }

    renderNotifications(data) {
        const container = document.getElementById('notificationsSection');
        
        if (!data.alerts || data.alerts.length === 0) {
            container.innerHTML = '';
            return;
        }

        let html = `
            <div class="bg-yellow-50 border border-yellow-200 rounded-xl p-4">
                <div class="flex items-center justify-between mb-2">
                    <h3 class="text-lg font-semibold text-yellow-800 flex items-center">
                        <i class="fas fa-bell mr-2"></i>
                        Уведомления (${data.total_alerts})
                    </h3>
                    <button onclick="this.parentElement.parentElement.remove()" class="text-yellow-600 hover:text-yellow-800">
                        <i class="fas fa-times"></i>
                    </button>
                </div>
                <div class="space-y-2">
        `;

        data.alerts.forEach(alert => {
            const alertClass = alert.type.includes('warning') ? 'bg-yellow-100 text-yellow-800' : 
                             alert.type.includes('error') ? 'bg-red-100 text-red-800' : 
                             'bg-blue-100 text-blue-800';
            
            html += `
                <div class="p-3 rounded-lg ${alertClass} flex items-start">
                    <i class="fas fa-exclamation-circle mt-1 mr-3"></i>
                    <span>${this.escapeHtml(alert.message)}</span>
                </div>
            `;
        });

        html += `
                </div>
            </div>
        `;

        container.innerHTML = html;
    }

    async loadMonthlySummary() {
        try {
            const response = await fetch('/analytics/monthly-summary/');
            if (!response.ok) throw new Error('Network response was not ok');
            
            const data = await response.json();
            this.renderMonthlySummary(data);
        } catch (error) {
            console.error('Error loading monthly summary:', error);
            document.getElementById('monthlySummary').innerHTML = '<p class="text-gray-500">Ошибка загрузки данных</p>';
        }
    }

    renderMonthlySummary(data) {
        const container = document.getElementById('monthlySummary');
        
        const savings = data.income - data.expenses;
        const savingsRate = data.income > 0 ? (savings / data.income * 100) : 0;
        
        container.innerHTML = `
            <div class="space-y-4">
                <div class="flex justify-between items-center">
                    <span class="text-gray-600">Период:</span>
                    <span class="font-semibold">${data.period}</span>
                </div>
                <div class="flex justify-between items-center">
                    <span class="text-gray-600">Доходы:</span>
                    <span class="font-semibold text-finance-green">+${data.income.toFixed(2)} ₽</span>
                </div>
                <div class="flex justify-between items-center">
                    <span class="text-gray-600">Расходы:</span>
                    <span class="font-semibold text-red-500">-${data.expenses.toFixed(2)} ₽</span>
                </div>
                <div class="flex justify-between items-center">
                    <span class="text-gray-600">Сбережения:</span>
                    <span class="font-semibold ${savings >= 0 ? 'text-finance-green' : 'text-red-500'}">
                        ${savings >= 0 ? '+' : ''}${savings.toFixed(2)} ₽
                    </span>
                </div>
                <div class="flex justify-between items-center">
                    <span class="text-gray-600">Норма сбережений:</span>
                    <span class="font-semibold ${savingsRate >= 20 ? 'text-finance-green' : savingsRate >= 10 ? 'text-yellow-500' : 'text-red-500'}">
                        ${savingsRate.toFixed(1)}%
                    </span>
                </div>
                ${data.top_expense_categories && data.top_expense_categories.length > 0 ? `
                    <div class="mt-4">
                        <p class="text-sm text-gray-600 mb-2">Топ категории расходов:</p>
                        ${data.top_expense_categories.map(cat => `
                            <div class="flex justify-between items-center text-sm mb-1">
                                <span>${this.escapeHtml(cat.category)}</span>
                                <span class="font-medium">${cat.amount.toFixed(2)} ₽</span>
                            </div>
                        `).join('')}
                    </div>
                ` : ''}
            </div>
        `;
    }

    async loadCategoryAnalysis() {
        try {
            const response = await fetch('/analytics/category-analysis/');
            if (!response.ok) throw new Error('Network response was not ok');
            
            const data = await response.json();
            this.renderCategoryAnalysis(data);
        } catch (error) {
            console.error('Error loading category analysis:', error);
            document.getElementById('categoryAnalysis').innerHTML = '<p class="text-gray-500">Ошибка загрузки данных</p>';
        }
    }

    renderCategoryAnalysis(data) {
        const container = document.getElementById('categoryAnalysis');
        
        if (Object.keys(data).length === 0) {
            container.innerHTML = '<p class="text-gray-500">Недостаточно данных для анализа</p>';
            return;
        }

        let html = '<div class="space-y-3">';
        
        Object.entries(data).forEach(([category, stats]) => {
            if (stats.expenses > 0) {
                const total = stats.income + stats.expenses;
                const expensePercentage = total > 0 ? (stats.expenses / total * 100) : 0;
                
                html += `
                    <div class="border-l-4 border-finance-green pl-3">
                        <div class="flex justify-between items-center mb-1">
                            <span class="font-medium text-gray-800">${this.escapeHtml(category)}</span>
                            <span class="text-sm text-red-500">-${stats.expenses.toFixed(2)} ₽</span>
                        </div>
                        <div class="w-full bg-gray-200 rounded-full h-2">
                            <div class="bg-red-500 h-2 rounded-full" style="width: ${expensePercentage}%"></div>
                        </div>
                        <div class="text-xs text-gray-500 mt-1">${stats.count} операций</div>
                    </div>
                `;
            }
        });
        
        html += '</div>';
        container.innerHTML = html;
    }

    async loadSpendingTrends() {
        try {
            const response = await fetch('/analytics/spending-trends/');
            if (!response.ok) throw new Error('Network response was not ok');
            
            const data = await response.json();
            this.renderSpendingTrends(data);
        } catch (error) {
            console.error('Error loading spending trends:', error);
            document.getElementById('spendingTrends').innerHTML = '<p class="text-gray-500">Ошибка загрузки данных</p>';
        }
    }

    renderSpendingTrends(data) {
        const container = document.getElementById('spendingTrends');
        
        const trendIcon = data.trend_direction === 'up' ? '↗️' : 
                         data.trend_direction === 'down' ? '↘️' : '➡️';
        
        const trendColor = data.trend_direction === 'up' ? 'text-red-500' : 
                          data.trend_direction === 'down' ? 'text-finance-green' : 'text-gray-500';
        
        container.innerHTML = `
            <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div class="text-center p-4 bg-gray-50 rounded-lg">
                    <div class="text-2xl font-bold text-gray-800">${data.total_expenses.toFixed(2)} ₽</div>
                    <div class="text-sm text-gray-600">Всего расходов</div>
                </div>
                <div class="text-center p-4 bg-gray-50 rounded-lg">
                    <div class="text-2xl font-bold text-gray-800">${data.average_daily.toFixed(2)} ₽</div>
                    <div class="text-sm text-gray-600">Среднедневные</div>
                </div>
                <div class="text-center p-4 bg-gray-50 rounded-lg">
                    <div class="text-2xl font-bold ${trendColor}">${trendIcon} ${(data.trend_strength * 100).toFixed(1)}%</div>
                    <div class="text-sm text-gray-600">Тренд</div>
                </div>
            </div>
            <div class="mt-4 text-sm text-gray-600">
                Анализ за последние ${data.period_days} дней
            </div>
        `;
    }

    async loadFinancialHealth() {
        try {
            const response = await fetch('/financial-health/advanced/');
            if (!response.ok) {
                if (response.status === 404) {
                    // Fallback к базовому endpoint
                    return await this.loadBasicFinancialHealth();
                }
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            this.renderFinancialHealth(data);
        } catch (error) {
            console.error('Error loading financial health:', error);
            this.renderFinancialHealthError(error);
        }
    }
    async loadBasicFinancialHealth() {
        try {
            const response = await fetch('/analytics/financial-health/');
            if (!response.ok) throw new Error('Network response was not ok');
            
            const data = await response.json();
            // Адаптируем данные к ожидаемому формату
            const adaptedData = {
                current_balance: 0, // Будет загружено отдельно
                health_score: data,
                interpretation: this.interpretHealthScore(data.score),
                historical_months: 3
            };
            
            // Загружаем текущий баланс
            const balanceResponse = await fetch('/balance/');
            if (balanceResponse.ok) {
                const balanceData = await balanceResponse.json();
                adaptedData.current_balance = balanceData.current_balance;
            }
            
            this.renderFinancialHealth(adaptedData);
        } catch (error) {
            throw new Error('Could not load financial health data');
        }
    }
        renderFinancialHealthError(error) {
        const healthContainer = document.getElementById('financialHealth');
        const recommendationsContainer = document.getElementById('healthRecommendations');
        
        healthContainer.innerHTML = `
            <div class="text-center py-8">
                <i class="fas fa-exclamation-triangle text-yellow-500 text-4xl mb-4"></i>
                <h3 class="text-lg font-semibold text-gray-800 mb-2">Ошибка загрузки данных</h3>
                <p class="text-gray-600 mb-4">Не удалось загрузить оценку финансового здоровья</p>
                <button onclick="location.reload()" class="bg-finance-blue text-white px-4 py-2 rounded-lg hover:bg-blue-600 transition duration-200">
                    <i class="fas fa-redo mr-2"></i>Попробовать снова
                </button>
            </div>
        `;
        
        recommendationsContainer.innerHTML = `
            <div class="space-y-3">
                <div class="p-3 bg-yellow-50 border border-yellow-200 rounded-lg">
                    <div class="flex items-start">
                        <i class="fas fa-info-circle text-yellow-500 mt-1 mr-3"></i>
                        <span class="text-sm">Обновите страницу или проверьте подключение</span>
                    </div>
                </div>
            </div>
        `;
    }
    renderFinancialHealth(data) {
        const healthContainer = document.getElementById('financialHealth');
        const recommendationsContainer = document.getElementById('healthRecommendations');
        
        // Визуализация оценки здоровья
        const score = data.health_score.score;
        const scoreColor = score >= 8 ? 'text-finance-green' : 
                          score >= 6 ? 'text-yellow-500' : 
                          score >= 4 ? 'text-orange-500' : 'text-red-500';
        
        const scoreWidth = Math.min(100, (score / 10) * 100);
        
        healthContainer.innerHTML = `
            <div class="space-y-6">
                <div class="text-center">
                    <div class="text-4xl font-bold ${scoreColor} mb-2">${score.toFixed(1)}/10</div>
                    <div class="text-lg text-gray-600">${data.interpretation}</div>
                </div>
                
                <div>
                    <div class="w-full bg-gray-200 rounded-full h-4 mb-2">
                        <div class="h-4 rounded-full ${score >= 8 ? 'bg-finance-green' : score >= 6 ? 'bg-yellow-500' : score >= 4 ? 'bg-orange-500' : 'bg-red-500'}" 
                             style="width: ${scoreWidth}%"></div>
                    </div>
                    <div class="flex justify-between text-sm text-gray-600">
                        <span>Низкий</span>
                        <span>Высокий</span>
                    </div>
                </div>
                
                ${data.health_score.components ? `
                    <div class="grid grid-cols-2 gap-4">
                        ${Object.entries(data.health_score.components).map(([component, value]) => `
                            <div class="text-center p-3 bg-gray-50 rounded-lg">
                                <div class="text-lg font-semibold ${value >= 8 ? 'text-finance-green' : value >= 6 ? 'text-yellow-500' : 'text-red-500'}">
                                    ${value.toFixed(1)}
                                </div>
                                <div class="text-xs text-gray-600 capitalize">${component}</div>
                            </div>
                        `).join('')}
                    </div>
                ` : ''}
                
                <div class="text-sm text-gray-600">
                    На основе анализа за ${data.historical_months} месяцев
                </div>
            </div>
        `;

        // Рекомендации (пока статические, можно заменить на данные из API)
        const recommendations = this.generateHealthRecommendations(score);
        recommendationsContainer.innerHTML = `
            <div class="space-y-3">
                ${recommendations.map(rec => `
                    <div class="p-3 bg-blue-50 border border-blue-200 rounded-lg">
                        <div class="flex items-start">
                            <i class="fas fa-lightbulb text-yellow-500 mt-1 mr-3"></i>
                            <span class="text-sm">${this.escapeHtml(rec)}</span>
                        </div>
                    </div>
                `).join('')}
            </div>
        `;
    }

    generateHealthRecommendations(score) {
        if (score >= 8) {
            return [
                "🎉 Продолжайте в том же духе! Ваши финансы в отличном состоянии.",
                "💡 Рассмотрите инвестиционные возможности для роста капитала.",
                "📈 Диверсифицируйте источники доходов для большей стабильности."
            ];
        } else if (score >= 6) {
            return [
                "👍 Хорошие показатели! Есть возможности для улучшения.",
                "💰 Увеличьте норму сбережений до 20% от доходов.",
                "📊 Проанализируйте крупные расходы на предмет оптимизации."
            ];
        } else if (score >= 4) {
            return [
                "💪 Стабильная ситуация, но требуется внимание к финансам.",
                "🎯 Создайте резервный фонд на 3-6 месяцев расходов.",
                "📝 Ведите детальный учет всех финансовых операций."
            ];
        } else {
            return [
                "⚠️ Требуется срочное внимание к финансовому состоянию.",
                "🔍 Проанализируйте все регулярные расходы на возможность сокращения.",
                "🎯 Рассмотрите варианты увеличения доходов.",
                "💼 Создайте четкий бюджет и придерживайтесь его."
            ];
        }
    }

    // ... остальные существующие методы (addTransaction, loadTransactions, renderTransactions, loadBalance, renderBalance, showNotification, escapeHtml) ...
    
    async addTransaction() {
        const form = document.getElementById('transactionForm');
        const submitButton = form.querySelector('button[type="submit"]');
        const originalText = submitButton.innerHTML;
        
        // Показываем состояние загрузки
        submitButton.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>Добавление...';
        submitButton.disabled = true;

        const formData = new FormData(form);
        
        const transaction = {
            amount: Math.abs(parseFloat(formData.get('amount'))),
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
                // Скрываем AI подсказки
                document.getElementById('aiSuggestionBadge').classList.add('hidden');
                document.getElementById('categorySuggestions').classList.add('hidden');
                
                await this.loadTransactions();
                await this.loadBalance();
                await this.loadNotifications();
                this.showNotification('Операция добавлена успешно!', 'success');
            } else {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Ошибка при добавлении операции');
            }
        } catch (error) {
            this.showNotification(error.message || 'Ошибка при добавлении операции', 'error');
            console.error('Error:', error);
        } finally {
            // Восстанавливаем кнопку
            submitButton.innerHTML = originalText;
            submitButton.disabled = false;
        }
    }

    async loadTransactions() {
        try {
            const response = await fetch('/transactions/');
            if (!response.ok) throw new Error('Network response was not ok');
            
            const transactions = await response.json();
            this.renderTransactions(transactions);
        } catch (error) {
            console.error('Error loading transactions:', error);
            this.showNotification('Ошибка загрузки операций', 'error');
        }
    }

    renderTransactions(transactions) {
        const table = document.getElementById('transactionsTable');
        if (!table) return;

        table.innerHTML = '';

        if (transactions.length === 0) {
            table.innerHTML = `
                <tr>
                    <td colspan="5" class="py-8 text-center text-gray-500">
                        <i class="fas fa-receipt text-4xl mb-2 block"></i>
                        Нет операций
                    </td>
                </tr>
            `;
            return;
        }

        transactions.forEach(transaction => {
            const row = document.createElement('tr');
            row.className = 'border-b border-gray-100 hover:bg-gray-50 fade-in';
            
            const date = new Date(transaction.date).toLocaleDateString('ru-RU', {
                year: 'numeric',
                month: 'short',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit'
            });
            
            const amountClass = transaction.type === 'income' ? 'text-finance-green' : 'text-red-500';
            const amountSign = transaction.type === 'income' ? '+' : '-';
            const typeBadge = transaction.type === 'income' 
                ? '<span class="bg-green-100 text-green-800 text-xs px-2 py-1 rounded-full">Доход</span>'
                : '<span class="bg-red-100 text-red-800 text-xs px-2 py-1 rounded-full">Расход</span>';

            row.innerHTML = `
                <td class="py-4 px-4 text-sm text-gray-600">${date}</td>
                <td class="py-4 px-4">${typeBadge}</td>
                <td class="py-4 px-4 font-medium text-gray-800">${this.escapeHtml(transaction.category)}</td>
                <td class="py-4 px-4 text-gray-600">${this.escapeHtml(transaction.description || '-')}</td>
                <td class="py-4 px-4 text-right font-semibold ${amountClass}">
                    ${amountSign}${Math.abs(transaction.amount).toFixed(2)} ₽
                </td>
            `;
            
            table.appendChild(row);
        });
    }

    async loadBalance() {
        try {
            const response = await fetch('/balance/');
            if (!response.ok) throw new Error('Network response was not ok');
            
            const balance = await response.json();
            this.renderBalance(balance);
        } catch (error) {
            console.error('Error loading balance:', error);
        }
    }

    renderBalance(balance) {
        const totalIncomeElement = document.getElementById('totalIncome');
        const totalExpensesElement = document.getElementById('totalExpenses');
        const currentBalanceElement = document.getElementById('currentBalance');
        
        if (totalIncomeElement) totalIncomeElement.textContent = `${balance.total_income.toFixed(2)} ₽`;
        if (totalExpensesElement) totalExpensesElement.textContent = `${balance.total_expenses.toFixed(2)} ₽`;
        
        if (currentBalanceElement) {
            currentBalanceElement.textContent = `${balance.current_balance.toFixed(2)} ₽`;
            
            // Добавляем цвет для баланса
            if (balance.current_balance > 0) {
                currentBalanceElement.className = 'text-2xl font-bold text-finance-green';
            } else if (balance.current_balance < 0) {
                currentBalanceElement.className = 'text-2xl font-bold text-red-500';
            } else {
                currentBalanceElement.className = 'text-2xl font-bold text-gray-800';
            }
        }
    }

    showNotification(message, type) {
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 p-4 rounded-lg shadow-lg text-white z-50 ${
            type === 'success' ? 'bg-finance-green' : 
            type === 'error' ? 'bg-red-500' :
            type === 'warning' ? 'bg-yellow-500' : 'bg-finance-blue'
        } transform translate-x-full transition-transform duration-300`;
        
        const icon = type === 'success' ? 'fa-check' : 
                    type === 'error' ? 'fa-exclamation-triangle' :
                    type === 'warning' ? 'fa-exclamation-circle' : 'fa-info-circle';
        
        notification.innerHTML = `
            <div class="flex items-center">
                <i class="fas ${icon} mr-2"></i>
                ${this.escapeHtml(message)}
            </div>
        `;
        
        document.body.appendChild(notification);
        
        // Анимация появления
        setTimeout(() => {
            notification.classList.remove('translate-x-full');
        }, 100);
        
        // Автоматическое скрытие
        setTimeout(() => {
            notification.classList.add('translate-x-full');
            setTimeout(() => {
                if (document.body.contains(notification)) {
                    document.body.removeChild(notification);
                }
            }, 300);
        }, 4000);
    }

    escapeHtml(unsafe) {
        if (!unsafe) return '';
        return unsafe
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }
}

// Инициализация приложения
document.addEventListener('DOMContentLoaded', () => {
    new FinanceTracker();
});