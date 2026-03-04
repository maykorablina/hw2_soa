# Marketplace API (SOA Homework 2)

RESTful API для маркетплейса с поддержкой ролевой модели доступа (RBAC), интеграцией с PostgreSQL и автоматической генерацией Swagger-документации.

## Требования
- Python 3.12
- Docker

## Запуск системы

### 1. Поднятие инфраструктуры

```bash
docker-compose up -d
```
Это запустит:
- `db`: PostgreSQL на порту `5432`
- `flyway`: Автоматическое применение миграций из `db/migration`

### 2. Подготовка Python-окружения

```bash
pip install -r requirements.txt
pip install PyYAML
```

### 3. Генерация кода
Сгенерируйте Pydantic-модели на основе OpenAPI спецификации (`openapi/product-api.yaml`):
```bash
python generate.py
```
или через Makefile:
```bash
make generate
```

### 4. Запуск приложения
Запуск FastAPI с помощью uvicorn:
```powershell
# Для Windows (у меня без него не запустилось)
$env:PYTHONUTF8=1 ; python -m uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
```
```bash
# Для macOS
PYTHONUTF8=1 uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
```

## Swagger UI

После запуска приложения Swagger UI будет доступен по адресу:
**[http://localhost:8080/docs](http://localhost:8080/docs)**

Там:
- Полное описание всех эндпоинтов.
- Схемы Request/Response.
- Описания кодов ошибок (`PRODUCT_NOT_FOUND`, `ACCESS_DENIED` и подобные)
- Возможность протестировать API (включая авторизацию через Bearer Token)

## Ролевая модель (RBAC)
В системе определены три роли:
- **USER**: Покупатель. Может просматривать товары и управлять своими заказами.
- **SELLER**: Продавец. Может управлять своими товарами и промокодами.
- **ADMIN**: Администратор. Полный доступ ко всем ресурсам системы.

Для тестирования защищенных эндпоинтов используйте механизм **Authorize** в Swagger UI, вставив JWT-токен, полученный после `POST /auth/login`.

## Структура проекта
- `app/main.py` — главный файл приложения и конфигурация OpenAPI
- `openapi/product-api.yaml` — спецификация API
- `app/routers/` — логика обработки запросов (Auth, Products, Orders, Promo Codes)
- `app/models/` — описание таблиц базы данных
- `db/migration/` — SQL-миграции базы данных
- `app/generated/` — код, написанный автоматически по схеме API 
