import re
from typing import Dict, List, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib
import os
import numpy as np

class TransactionCategorizer:
    def __init__(self):
        self.model = None
        self.vectorizer = None
        self.categories = {
            'food': ['еда', 'продукты', 'магазин', 'супермаркет', 'ресторан', 'кафе', 'столовая', 'обед', 'ужин', 'завтрак'],
            'transport': ['транспорт', 'бензин', 'такси', 'метро', 'автобус', 'проезд', 'заправка', 'парковка', 'топливо'],
            'entertainment': ['кино', 'театр', 'концерт', 'развлечения', 'игры', 'хобби', 'отдых', 'караоке', 'боулинг'],
            'utilities': ['коммунальные', 'квартплата', 'электричество', 'вода', 'газ', 'интернет', 'телефон', 'жкх'],
            'health': ['здоровье', 'врач', 'аптека', 'больница', 'медицина', 'страхование', 'стоматолог'],
            'education': ['образование', 'курсы', 'книги', 'учеба', 'обучение', 'школа', 'университет'],
            'shopping': ['покупки', 'одежда', 'техника', 'онлайн', 'магазин', 'сумка', 'аксессуары'],
            'salary': ['зарплата', 'доход', 'аванс', 'заработок', 'перевод', 'оплата'],
            'other': ['другое', 'прочее', 'прочие', 'разное']
        }
        self.model_path = "category_model.pkl"
        self.load_or_train_model()
    
    def _generate_training_data(self) -> Tuple[List[str], List[str]]:
        """Генерирует тренировочные данные с одинаковым количеством samples"""
        texts = []
        labels = []
        
        # Базовые ключевые слова для каждой категории
        for category, keywords in self.categories.items():
            for keyword in keywords:
                texts.append(keyword)
                labels.append(category)
        
        # Дополнительные примеры с расширенным словарем
        additional_examples = [
            # Food
            ('макдональдс', 'food'),
            ('пятерочка', 'food'),
            ('перекресток', 'food'),
            ('магнит', 'food'),
            ('ашан', 'food'),
            ('кебаб', 'food'),
            ('суши', 'food'),
            ('пицца', 'food'),
            ('кофе', 'food'),
            ('столовая', 'food'),
            
            # Transport
            ('яндекс такси', 'transport'),
            ('uber', 'transport'),
            ('ситимобил', 'transport'),
            ('бензин', 'transport'),
            ('азс', 'transport'),
            ('лукойл', 'transport'),
            ('парковка', 'transport'),
            ('штраф', 'transport'),
            ('проездной', 'transport'),
            ('метро', 'transport'),
            
            # Utilities
            ('мтс', 'utilities'),
            ('билайн', 'utilities'),
            ('теле2', 'utilities'),
            ('мегафон', 'utilities'),
            ('ростелеком', 'utilities'),
            ('квартплата', 'utilities'),
            ('электроэнергия', 'utilities'),
            ('газ', 'utilities'),
            ('вода', 'utilities'),
            ('отопление', 'utilities'),
            
            # Health
            ('аптека', 'health'),
            ('поликлиника', 'health'),
            ('больница', 'health'),
            ('стоматолог', 'health'),
            ('терапевт', 'health'),
            ('анализы', 'health'),
            ('витамины', 'health'),
            ('страховка', 'health'),
            ('массаж', 'health'),
            ('спортзал', 'health'),
            
            # Salary
            ('зарплата', 'salary'),
            ('аванс', 'salary'),
            ('премия', 'salary'),
            ('доход', 'salary'),
            ('перевод', 'salary'),
            ('заработок', 'salary'),
            ('оплата', 'salary'),
            ('дивиденды', 'salary'),
            ('проценты', 'salary'),
            ('аренда', 'salary'),
            
            # Shopping
            ('одежда', 'shopping'),
            ('обувь', 'shopping'),
            ('техника', 'shopping'),
            ('телефон', 'shopping'),
            ('ноутбук', 'shopping'),
            ('подарок', 'shopping'),
            ('украшения', 'shopping'),
            ('косметика', 'shopping'),
            ('парфюм', 'shopping'),
            ('аксессуары', 'shopping'),
            
            # Entertainment
            ('кино', 'entertainment'),
            ('театр', 'entertainment'),
            ('концерт', 'entertainment'),
            ('музей', 'entertainment'),
            ('выставка', 'entertainment'),
            ('клуб', 'entertainment'),
            ('бар', 'entertainment'),
            ('ресторан', 'entertainment'),
            ('кафе', 'entertainment'),
            ('отдых', 'entertainment'),
            
            # Education
            ('курсы', 'education'),
            ('книги', 'education'),
            ('учебники', 'education'),
            ('репетитор', 'education'),
            ('школа', 'education'),
            ('университет', 'education'),
            ('конференция', 'education'),
            ('семинар', 'education'),
            ('тренинг', 'education'),
            ('образование', 'education')
        ]
        
        for text, label in additional_examples:
            texts.append(text)
            labels.append(label)
        
        # Добавляем синонимы и варианты написания
        synonyms = [
            ('мак', 'food'),
            ('бургер', 'food'),
            ('гамбургер', 'food'),
            ('чизбургер', 'food'),
            ('картошка', 'food'),
            ('кола', 'food'),
            ('напиток', 'food'),
            ('сок', 'food'),
            ('вода', 'food'),
            ('хлеб', 'food'),
            ('молоко', 'food'),
            ('сыр', 'food'),
            ('мясо', 'food'),
            ('рыба', 'food'),
            ('овощи', 'food'),
            ('фрукты', 'food')
        ]
        
        for text, label in synonyms:
            texts.append(text)
            labels.append(label)
        
        return texts, labels
    
    def load_or_train_model(self):
        """Загружает модель или обучает новую"""
        if os.path.exists(self.model_path):
            try:
                self.model = joblib.load(self.model_path)
                print("✅ ML модель загружена из файла")
            except Exception as e:
                print(f"⚠️ Ошибка загрузки модели: {e}. Обучаем новую модель...")
                self.train_model()
        else:
            print("📚 ML модель не найдена. Обучаем новую...")
            self.train_model()
    
    def train_model(self):
        """Обучает модель с проверкой данных"""
        texts, labels = self._generate_training_data()
        
        # Проверяем соответствие размеров
        if len(texts) != len(labels):
            raise ValueError(f"Несоответствие размеров: texts={len(texts)}, labels={len(labels)}")
        
        print(f"📊 Размер тренировочных данных: {len(texts)} примеров")
        print(f"🏷️ Распределение по категориям: {dict(zip(*np.unique(labels, return_counts=True)))}")
        
        # Создаем и обучаем модель
        self.model = Pipeline([
            ('tfidf', TfidfVectorizer(
                ngram_range=(1, 2),
                max_features=1000,
                stop_words=None
            )),
            ('clf', MultinomialNB(alpha=0.1))
        ])
        
        # Разделяем на тренировочную и тестовую выборки
        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels, test_size=0.2, random_state=42, stratify=labels
        )
        
        # Обучаем модель
        self.model.fit(X_train, y_train)
        
        # Оцениваем качество
        train_score = self.model.score(X_train, y_train)
        test_score = self.model.score(X_test, y_test)
        
        print(f"🎯 Точность на тренировочных данных: {train_score:.3f}")
        print(f"🎯 Точность на тестовых данных: {test_score:.3f}")
        
        # Сохраняем модель
        joblib.dump(self.model, self.model_path)
        print("💾 ML модель сохранена")
    
    def predict_category(self, description: str, amount: float) -> str:
        """Предсказывает категорию на основе описания и суммы"""
        if not description or not description.strip():
            return self._fallback_category(amount)
        
        description_lower = description.lower().strip()
        
        # Быстрая проверка по ключевым словам
        quick_category = self._quick_category_check(description_lower, amount)
        if quick_category != 'other':
            return quick_category
        
        # Используем ML модель
        try:
            predicted = self.model.predict([description_lower])[0]
            probabilities = self.model.predict_proba([description_lower])[0]
            confidence = max(probabilities)
            
            # Если уверенность низкая, используем эвристики
            if confidence < 0.3:
                return self._heuristic_category(description_lower, amount)
            
            return predicted
        except Exception as e:
            print(f"⚠️ Ошибка ML предсказания: {e}")
            return self._heuristic_category(description_lower, amount)
    
    def _quick_category_check(self, description: str, amount: float) -> str:
        """Быстрая проверка по ключевым словам"""
        description_lower = description.lower()
        
        # Если сумма положительная - вероятно доход
        if amount > 0:
            income_keywords = ['зарплата', 'аванс', 'доход', 'перевод', 'возврат', 'премия', 'дивиденды']
            if any(keyword in description_lower for keyword in income_keywords):
                return 'salary'
            # Если в описании есть числа (возможно, номер счета) и сумма положительная
            if re.search(r'\d{4,}', description_lower):
                return 'salary'
            return 'salary'  # По умолчанию для доходов
        
        # Проверяем каждую категорию расходов
        category_keywords = {
            'food': ['макдональдс', 'пятерочка', 'магнит', 'ашан', 'еда', 'продукты', 'ресторан', 'кафе', 'столовая'],
            'transport': ['такси', 'бензин', 'метро', 'автобус', 'заправка', 'парковка', 'штраф'],
            'utilities': ['мтс', 'билайн', 'теле2', 'квартплата', 'электричество', 'газ', 'вода', 'интернет'],
            'health': ['аптека', 'поликлиника', 'больница', 'стоматолог', 'врач', 'анализы'],
            'shopping': ['одежда', 'обувь', 'техника', 'телефон', 'ноутбук', 'покупки'],
            'entertainment': ['кино', 'театр', 'концерт', 'клуб', 'бар', 'отдых']
        }
        
        for category, keywords in category_keywords.items():
            if any(keyword in description_lower for keyword in keywords):
                return category
        
        return 'other'
    
    def _heuristic_category(self, description: str, amount: float) -> str:
        """Эвристическая категоризация на основе сложных правил"""
        description_lower = description.lower()
        
        # Паттерны для специфичных случаев
        patterns = [
            (r'(мак|бургер|чизбургер|картош|наггетс)', 'food'),
            (r'(пятер|магнит|ашан|перекрест|лента|метро)', 'food'),
            (r'(такс|uber|ситимобил|бензин|азс|лукойл)', 'transport'),
            (r'(мтс|билайн|теле2|мегафон|ростелеком)', 'utilities'),
            (r'(аптек|поликлиник|больниц|стоматолог|врач)', 'health'),
            (r'(одежд|обувь|техник|телефон|ноутбук)', 'shopping'),
            (r'(кино|театр|концерт|клуб|бар|ресторан)', 'entertainment'),
            (r'(курс|книг|учебник|репетитор|школ|универ)', 'education')
        ]
        
        for pattern, category in patterns:
            if re.search(pattern, description_lower):
                return category
        
        return 'other'
    
    def _fallback_category(self, amount: float) -> str:
        """Категория по умолчанию при отсутствии описания"""
        return 'salary' if amount > 0 else 'other'
    
    def get_category_probabilities(self, description: str) -> Dict[str, float]:
        """Возвращает вероятности для всех категорий"""
        if not description or not self.model:
            return {}
        
        try:
            probabilities = self.model.predict_proba([description.lower()])[0]
            categories = self.model.classes_
            return dict(zip(categories, probabilities))
        except Exception as e:
            print(f"⚠️ Ошибка получения вероятностей: {e}")
            return {}

# Глобальный экземпляр категоризатора
categorizer = TransactionCategorizer()