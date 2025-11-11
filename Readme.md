# 💰 Finance Tracker

<div align="center">

![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2CA5E0?style=for-the-badge&logo=docker&logoColor=white)
![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)

**Современное веб-приложение для отслеживания личных финансов с красивым интерфейсом**

[Особенности](#особенности) • [Установка](#установка) • [Использование](#использование) • [API](#api) • [Разработка](#разработка)

</div>

## 📸 Демонстрация

![Finance Tracker Interface](https://via.placeholder.com/800x400/3B82F6/FFFFFF?text=Finance+Tracker+Demo)
*Интерфейс приложения - современный и интуитивно понятный*

## 🚀 Особенности

### 💫 Основной функционал
- ✅ **Учет доходов и расходов** - простой ввод операций
- ✅ **Автоматический расчет баланса** -实时 обновление
- ✅ **Категоризация операций** - гибкая система категорий
- ✅ **История операций** - полная история всех транзакций
- ✅ **Визуализация финансов** - наглядные карточки баланса

### 🎨 Пользовательский интерфейс
- ✨ **Современный дизайн** - Tailwind CSS + красивые компоненты
- 📱 **Адаптивность** - оптимизация для всех устройств
- 🎯 **Интуитивный UX** - простое и понятное управление
- ⚡ **Real-time обновления** - мгновенное отображение изменений

### 🔧 Технические преимущества
- 🐳 **Docker контейнеризация** - простая установка и развертывание
- 🗄️ **PostgreSQL** - надежное хранение данных
- 🔒 **Валидация данных** - на фронтенде и бэкенде
- 📊 **REST API** - готовый API для расширения

## 🛠 Технологии

**Backend:**
- **FastAPI** - современный Python фреймворк
- **SQLAlchemy** - ORM для работы с БД
- **PostgreSQL** - реляционная база данных
- **Pydantic** - валидация данных

**Frontend:**
- **HTML5** + **JavaScript** - чистая верстка
- **Tailwind CSS** - утилитарный CSS фреймворк
- **Font Awesome** - иконки

**Infrastructure:**
- **Docker** - контейнеризация
- **Docker Compose** - оркестрация контейнеров

## 📦 Установка

### Docker (рекомендуется)

1. **Клонируйте репозиторий:**
```bash
git clone https://github.com/yourusername/finance-tracker.git
cd finance-tracker
docker-compose up --build
http://localhost:8000