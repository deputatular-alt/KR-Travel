# Kyrgyzstan Travel — бэкенд

Django 6 + Django REST Framework. Отдаёт главную страницу (`Kyrgyzstan Travel.html`) и JSON API для каталога регионов, направлений, туров и заявок на бронирование.

Полное техническое задание и карта покрытия бэкенда: [TECH_SPEC.md](TECH_SPEC.md).

## Структура

| Файл | Назначение |
| --- | --- |
| `config/settings.py` | Настройки, чтение переменных окружения и `.env`, безопасность, DRF |
| `config/urls.py` | Маршруты: сайт, API, токен-аутентификация, DRF-логин |
| `travel/models.py` | Модели `Region`, `Destination`, `Tour`, `Booking`, валидаторы |
| `travel/serializers.py` | DRF-сериализаторы и валидация входящих заявок |
| `travel/filters.py` | Фильтрация каталога по параметрам запроса |
| `travel/permissions.py` | Права доступа к заявкам |
| `travel/views.py` | ViewSets и health-check |
| `travel/admin.py` | Панель администрирования |
| `travel/migrations/0003_seed_travel_data.py` | Начальные данные (регионы, направления, туры) |
| `travel/tests.py` | Тесты API и валидации |

## Запуск

```powershell
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py runserver
```

Сайт: `http://127.0.0.1:8000/`, админка: `http://127.0.0.1:8000/admin/`, API: `http://127.0.0.1:8000/api/`.

Создание администратора:

```powershell
.\venv\Scripts\python.exe manage.py createsuperuser
```

## Переменные окружения

Скопируйте `.env.example` в `.env` и заполните значения (`.env` добавлен в `.gitignore`). Переменные окружения ОС имеют приоритет над `.env`.

| Переменная | По умолчанию (dev) | Описание |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | случайный на процесс | Секретный ключ; **обязателен** при `DJANGO_DEBUG=False` |
| `DJANGO_DEBUG` | `True` | Режим отладки |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` | Разрешённые хосты через запятую |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | пусто | Доверенные origin для CSRF |
| `BOOKING_THROTTLE_RATE` | `10/hour` | Лимит POST `/api/bookings/` с одного IP |

## API

Формат ответа каталога — массив объектов (без пагинации, как ожидает фронтенд).

| Метод и путь | Доступ | Описание |
| --- | --- | --- |
| `GET /api/regions/` | все | Список регионов |
| `GET /api/destinations/` | все | Направления |
| `GET /api/tours/` | все | Туры |
| `POST /api/bookings/` | все | Создать заявку на бронирование |
| `GET /api/bookings/`, `GET /api/bookings/{id}/` | только `is_staff` | Просмотр заявок |
| `GET /api/health/` | все | Проверка доступности БД |
| `POST /api/token/` | все | Получить API-токен по `username`/`password` |
| `GET /api/auth/...` | все | Сессионный логин для browsable API |
| `GET /api/` | все | Корень API (список эндпоинтов) |

### Параметры каталога

- Общие для всех: `?search=...`, `?ordering=...` (DRF `SearchFilter` / `OrderingFilter`).
- `GET /api/tours/`: `region` (имя или id), `difficulty`, `tags`, `min_price`, `max_price`.
- `GET /api/destinations/`: `region` (имя или id), `tags`.

Пример: `GET /api/tours/?region=Naryn&min_price=400&max_price=900&ordering=price`.

### Создание заявки

`POST /api/bookings/` (JSON):

```json
{
  "tour": 1,
  "guest_name": "Айбек Токтобаев",
  "email": "aibek@example.com",
  "guests": 2,
  "date": "2027-07-15"
}
```

`date` необязателен (`null` или пустое значение); `guests` — от 1 до 20; дата не может быть в прошлом; email приводится к нижнему регистру. Ответ содержит `id`, `tour_name`, `created_at` и т. д.

### Аутентификация для API

Для чтения заявок нужна сессия администратора (`/api/auth/login/`) или токен:

```powershell
.\venv\Scripts\python.exe manage.py drf_create_token <username>
```

Затем передавайте заголовок `Authorization: Token <токен>`. Токены также создаются через `POST /api/token/` и управляются в админке.

## Безопасность

- Секретный ключ не хранится в репозитории: в проде берётся из `DJANGO_SECRET_KEY`, в dev генерируется временный при запуске.
- Чтение персональных данных заявок (`/api/bookings/`) доступно только staff-пользователям; публичный API позволяет лишь отправить заявку.
- Публичная отправка заявок ограничена по частоте (`BOOKING_THROTTLE_RATE`).
- При `DJANGO_DEBUG=False` включаются HTTPS-redirect, безопасные cookie и HSTS.

## Проверка

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py test
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

## База данных

По умолчанию используется `db.sqlite3`. Для PostgreSQL задайте `DATABASES` в `config/settings.py` через переменные окружения и выполните `migrate`. Миграция `0003_seed_travel_data` наполняет каталог начальными данными; существующие данные при миграциях не удаляются.
