# Техническое задание: бэкенд «Kyrgyzstan Travel»

Версия: 1.0 · Дата: 2026-12-24 · Статус: **реализовано и покрыто тестами (14/14)**

---

## 1. Цель и границы

Бэкенд обеспечивает:
1. Отдачу главной страницы сайта (`Kyrgyzstan Travel.html`).
2. Публичное JSON API каталога: регионы, направления (достопримечательности), туры.
3. Приём заявок на бронирование с валидацией и защитой от злоупотреблений.
4. Панель администрирования контентом и заявками.
5. Аутентификацию для приватных данных (заявки) и служебный health-check.

**Вне границ:** вёрстка/JS фронтенда, платёжные шлюзы, рассылка email, содержит личный кабинет пользователя (при необходимости — см. раздел 12 «Бэклог»).

**Принцип обратной совместимости:** контракт `/api/regions/`, `/api/destinations/`, `/api/tours/`, `POST /api/bookings/` не изменился — главная страница работает без правок. Все новые поля в ответах аддитивные.

---

## 2. Стек и архитектура

| Слой | Технология |
| --- | --- |
| Ядро | Django 6.1.4 (Python 3.12) |
| API | Django REST Framework 3.18.3 |
| Аутентификация API | `rest_framework.authtoken` (Token) + SessionAuthentication |
| БД (dev) | SQLite (`db.sqlite3`) |
| БД (prod) | PostgreSQL (рекомендуется; настройка через `DATABASES`) |
| Статика | `django.contrib.staticfiles`, `STATIC_ROOT` |
| Конфигурация | Переменные окружения ОС и/или `.env` (загружается автоматически) |

### Карта файлов

| Файл | Ответственность | Статус |
| --- | --- | --- |
| `manage.py` | CLI Django | готово |
| `config/settings.py` | Настройки, секреты, DRF, security | готово |
| `config/urls.py` | Маршруты сайта, API, токена, DRF-логина | готово |
| `config/wsgi.py`, `config/asgi.py` | Точки входа сервера | готово |
| `travel/models.py` | Модели, валидаторы, `clean()`, `total_price` | готово |
| `travel/serializers.py` | Сериализация и валидация ввода | готово |
| `travel/filters.py` | Фильтрация каталога по query-параметрам | готово |
| `travel/permissions.py` | `BookingPermission` | готово |
| `travel/views.py` | ViewSets, `health_check` | готово |
| `travel/urls.py` | Роутер API + health | готово |
| `travel/admin.py` | Админка | готово |
| `travel/migrations/0001…0004` | Схема, seed, индексы/валидаторы | готово |
| `travel/tests.py` | 14 автоматических тестов | готово |
| `.env.example`, `.gitignore`, `README.md`, `TECH_SPEC.md` | Документация и конфигурация | готово |

Разделение логики: **модели** → ограничения целостности; **сериализаторы** → валидация JSON; **фильтры** → разбор query-параметров; **permissions** → доступ; **views** → оркестрация; **admin** → управление данными. Бизнес-логика не дублируется в шаблонах.

---

## 3. Конфигурация, секреты и переменные окружения

### 3.1 Как правильно сделать `DJANGO_SECRET_KEY`

**Никогда** не коммитьте ключ в Git и не используйте ключ вида `django-insecure-...` в проде.

Генерация (PowerShell, из корня проекта):

```powershell
.\venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Создание `.env` одной командой (ключ не выводится на экран, файл уже в `.gitignore`):

```powershell
$key = .\venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
@"
DJANGO_SECRET_KEY=$key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,[::1]
"@ | Set-Content -Encoding utf8 .env
```

Проверка, что `.env` не попадёт в репозиторий:

```powershell
git check-ignore -v .env
```

**Поведение приложения:**
- `config.settings.load_dotenv()` читает `.env` (UTF-8 и UTF-8 с BOM, комментарии, кавычки) и **не перезаписывает** переменные, уже заданные в ОС.
- При `DJANGO_DEBUG=True` и отсутствии `DJANGO_SECRET_KEY` генерируется случайный ключ на время процесса (сессии сбрасываются при перезапуске) — удобно для быстрого старта.
- При `DJANGO_DEBUG=False` отсутствие `DJANGO_SECRET_KEY` или `DJANGO_ALLOWED_HOSTS` вызывает `ImproperlyConfigured` (fail-fast, запуск невозможен).

**Ротация ключа:** сгенерировать новый → заменить в `.env`/секрет-менеджере → перезапустить процесс. Побочный эффект: существующие сессии, токены с подписью и подписанные cookie станут недействительными; токены DRF хранятся в БД и останутся валидными.

### 3.2 Переменные окружения

| Переменная | Dev-значение по умолчанию | Prod | Назначение |
| --- | --- | --- | --- |
| `DJANGO_SECRET_KEY` | случайный на процесс | **обязательна** | Криптографический ключ Django |
| `DJANGO_DEBUG` | `True` | `False` | Режим отладки |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` | **обязательна** | Разрешённые `Host`, список через запятую |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | пусто | при необходимости | Доверенные origin (`https://...`) для POST с другого домена |
| `BOOKING_THROTTLE_RATE` | `10/hour` | на усмотрение | Лимит `POST /api/bookings/` (синтаксис DRF: `5/minute`, `100/day`) |

Для PostgreSQL дополнительно вынести в переменные `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` и собрать `DATABASES` в `config/settings.py`; пароль БД хранить только в окружении/секрет-менеджере.

### 3.3 Что включается при `DJANGO_DEBUG=False`

- `SECURE_SSL_REDIRECT = True`
- `SESSION_COOKIE_SECURE = True`, `CSRF_COOKIE_SECURE = True`
- `SECURE_HSTS_SECONDS = 31536000`, `SECURE_HSTS_INCLUDE_SUBDOMAINS = True`
- `SECURE_CONTENT_TYPE_NOSNIFF = True`
- `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`

Требование инфраструктуры: TLS terminating на Nginx/балансировщике с передачей `X-Forwarded-Proto`.

---

## 4. Модель данных

### `travel.Region`
| Поле | Тип | Ограничения |
| --- | --- | --- |
| `id` | BigAutoField | PK |
| `name` | CharField(100) | обязательное |
| `name_ky` | CharField(100) | `blank=True` |
| `location_count` | PositiveIntegerField | default=0 |

Сортировка: `name`. Уникальность имён не накладывается (seed использует `update_or_create(name=...)`).

### `travel.Destination`
| Поле | Тип | Ограничения |
| --- | --- | --- |
| `id` | BigAutoField | PK |
| `name` | CharField(150) | обязательное |
| `region` | FK → Region | `CASCADE`, `related_name='destinations'` |
| `tags` | CharField(255) | обязательное, строка тегов через запятую |
| `elevation` | CharField(50) | `blank=True` |
| `coordinates` | CharField(50) | `blank=True` |

Индекс: `(region, name)`. Сортировка: `name`.

### `travel.Tour`
| Поле | Тип | Ограничения |
| --- | --- | --- |
| `id` | BigAutoField | PK |
| `name` | CharField(150) | обязательное |
| `region` | FK → Region | `CASCADE`, `related_name='tours'` |
| `duration` | CharField(100) | обязательное |
| `difficulty` | CharField(50) | обязательное |
| `price` | DecimalField(10,2) | `>= 0`, USD |
| `rating` | DecimalField(2,1) | `0…5` |
| `review_count` | PositiveIntegerField | default=0 |
| `tags` | CharField(255) | обязательное |

Индекс: `(region, price)`. Сортировка: `-rating, name`.

### `travel.Booking`
| Поле | Тип | Ограничения |
| --- | --- | --- |
| `id` | BigAutoField | PK |
| `tour` | FK → Tour | `CASCADE`, `related_name='bookings'` |
| `guest_name` | CharField(150) | обязательное, не пустое после `strip()` |
| `email` | EmailField(254) | обязательное, нормализуется в нижний регистр |
| `guests` | PositiveIntegerField | `1…20`, default=1 |
| `date` | DateField | `null=True`, `blank=True`, не раньше сегодняшнего дня |
| `created_at` | DateTimeField | `auto_now_add=True`, read-only |

Индекс: `(-created_at)`. Сортировка: `-created_at`. Вычисляемое свойство `total_price = tour.price * guests`.

### Миграции и данные
- `0001_initial`, `0002_*` — базовая схема и русские `verbose_name`.
- `0003_seed_travel_data` — идемпотентный seed: 7 регионов, 3 направления, 6 туров (`update_or_create`).
- `0004_*` — валидаторы, ordering, индексы. Все операции аддитивные, существующие записи не удаляются.
- Требование: `makemigrations --check --dry-run` не показывает расхождений; `migrate` проходит без ручных правок.

---

## 5. API-контракт

Базовый путь: `/api/`. Формат: JSON. Пагинация **отключена намеренно** (фронтенд ожидает массив). Ошибки валидации: `{"field": ["сообщение"]}`; ошибки доступа: `{"detail": "..."}`.

### 5.1 Таблица эндпоинтов

| Метод | Путь | Права | Описание |
| --- | --- | --- | --- |
| GET | `/api/` | все | Корень роутера (список коллекций) |
| GET | `/api/health/` | все | Проверка БД: `{"status": "ok", "database": "ok"}`, при сбое `503` |
| GET | `/api/regions/` | все | Список регионов |
| GET | `/api/regions/{id}/` | все | Регион по id |
| GET | `/api/destinations/` | все | Список направлений |
| GET | `/api/destinations/{id}/` | все | Направление по id |
| GET | `/api/tours/` | все | Список туров |
| GET | `/api/tours/{id}/` | все | Тур по id |
| POST | `/api/bookings/` | все | Создать заявку → `201` |
| GET | `/api/bookings/` | `is_staff` | Список заявок → `200` / `403` |
| GET | `/api/bookings/{id}/` | `is_staff` | Заявка по id → `200` / `403`, `404` |
| POST | `/api/token/` | все | Получить токен по `username`+`password` |
| GET/POST | `/api/auth/login/`, `/api/auth/logout/` | все | Сессионный логин для browsable API |
| GET | `/admin/` | `is_staff` | Панель администрирования |

Методы `PUT/PATCH/DELETE` для `/api/bookings/` **не поддерживаются** (`405`) — заявки создаются через API и обрабатываются в админке.

### 5.2 Формы ответов

**Region**
```json
{"id": 1, "name": "Naryn", "name_ky": "Нарын", "location_count": 8}
```

**Destination**
```json
{"id": 1, "name": "Son-Kul", "region": "Naryn", "region_id": 2,
 "tags": "Юрты,Озеро", "elevation": "3016", "coordinates": "41.83° N, 75.16° E"}
```

**Tour**
```json
{"id": 1, "name": "Конная степь", "region": "Naryn", "region_id": 2,
 "duration": "4 дня", "difficulty": "Средняя", "price": "480.00",
 "rating": "4.9", "review_count": 78, "tags": "Конный,Юрты"}
```

**Booking** (создание/чтение)
```json
{"id": 1, "tour": 1, "tour_name": "Конная степь", "guest_name": "Айбек Токтобаев",
 "email": "aibek@example.com", "guests": 2, "date": "2027-07-15",
 "created_at": "2026-12-24T14:00:00Z"}
```

### 5.3 Параметры запросов каталога

| Параметр | Применимость | Семантика |
| --- | --- | --- |
| `search` | все коллекции | DRF `SearchFilter` по полям (`name`, `tags`, `difficulty`, `region__name`, `name_ky`) |
| `ordering` | все коллекции | Поля модели, напр. `ordering=price`, `ordering=-rating` |
| `region` | tours, destinations | Имя региона (без учёта регистра, поддерживается кириллица) или числовой `id` |
| `difficulty` | tours | Сложность без учёта регистра (кириллица включительно) |
| `tags` | tours, destinations | Подстрока в тегах |
| `min_price`, `max_price` | tours | Decimal; нечисловое значение или `min > max` → `400` |

Пример: `GET /api/tours/?region=Naryn&min_price=400&max_price=900&ordering=price`.

### 5.4 Создание заявки — правила валидации

| Правило | Код ответа при нарушении |
| --- | --- |
| `tour` — существующий id тура | `400` |
| `guest_name` — строка, не пустая после `strip()`, ≤ 150 | `400` |
| `email` — валидный email, приводится к нижнему регистру | `400` |
| `guests` — целое `1…20`, по умолчанию `1` | `400` |
| `date` — `null`/опущено или дата ≥ сегодня | `400` |
| Более `BOOKING_THROTTLE_RATE` POST с одного клиента | `429` |

---

## 6. Аутентификация и матрица прав

| Роль | Сайт | Каталог | Создать заявку | Читать заявки (API) | Админка |
| --- | --- | --- | --- | --- | --- |
| Аноним | ✓ | ✓ | ✓ (с лимитом) | ✗ `403` | ✗ |
| Пользователь (`is_staff=False`) | ✓ | ✓ | ✓ (с лимитом) | ✗ `403` | ✗ |
| Сотрудник (`is_staff=True`) | ✓ | ✓ | ✓ | ✓ | ✓ |

**Способы авторизации для API/админки:**
1. Сессия: `POST /api/auth/login/` (или `/admin/login/`) + cookie `sessionid` и CSRF-токен для unsafe-методов.
2. Токен: `POST /api/token/` с `{"username": "...", "password": "..."}` → `{"token": "..."}`; заголовок `Authorization: Token <token>`.
3. Создание токена из CLI: `manage.py drf_create_token <username>`; токены видны в админке (`Tokens`).

Пароли хранятся только в хешированном виде через стандартный `User.objects.create_user` / `createsuperuser` (PBKDF2 по умолчанию), валидаторы паролей включены.

---

## 7. Требования безопасности

| № | Требование | Реализация |
| --- | --- | --- |
| S1 | Секреты вне репозитория | `DJANGO_SECRET_KEY` из env/`.env`, `.env` в `.gitignore`, fail-fast в проде |
| S2 | Защита PII заявок | `BookingPermission`: чтение только `is_staff` |
| S3 | Защита от спама/перегрузки | `ScopedRateThrottle` scope `booking` на `create` |
| S4 | Валидация ввода на границе | Сериализатор + валидаторы моделей, `clean()` в админке |
| S5 | CSRF | `CsrfViewMiddleware`, SessionAuthentication, `CSRF_TRUSTED_ORIGINS` |
| S6 | Транспорт | HTTPS + HSTS + secure cookies при `DEBUG=False` |
| S7 | Защита от SQL-инъекций | Только Django ORM, параметризованные запросы |
| S8 | Безопасная сериализация | Явный список `fields` во всех сериализаторах |
| S9 | Нет дублирования секретов в логах | Не логировать `DJANGO_SECRET_KEY`, токены, email гостей в общий доступ |
| S10 | Контроль зависимостей | Фиксированные версии в `requirements.txt` (UTF-8) |

---

## 8. Функциональные требования и критерии приёмки

| ID | Требование | Критерий приёмки | Статус |
| --- | --- | --- | --- |
| FR-01 | Главная страница отдаётся Django | `GET /` → `200`, содержит `/api/tours/`, `/api/bookings/` | ✅ |
| FR-02 | Каталог регионов | `GET /api/regions/` → массив с `id, name, name_ky, location_count` | ✅ |
| FR-03 | Каталог направлений | `GET /api/destinations/` → массив с `region` (строка) и `region_id` | ✅ |
| FR-04 | Каталог туров | `GET /api/tours/` → массив с ценой, рейтингом, тегами | ✅ |
| FR-05 | Seed-данные | После `migrate` есть 7 регионов, 3 направления, 6 туров | ✅ |
| FR-06 | Фильтрация и поиск | `region`, `difficulty`, `tags`, `min_price`, `max_price`, `search`, `ordering` работают; неверный `min_price` → `400` | ✅ |
| FR-07 | Отправка заявки | `POST /api/bookings/` → `201`, запись в БД, ответ с `id` и `tour_name` | ✅ |
| FR-08 | Валидация заявки | `guests=0/21`, прошлая дата, плохой email, пустое имя, несуществующий `tour` → `400`, записи не создаются | ✅ |
| FR-09 | Опциональная дата | `date=null` → `201` | ✅ |
| FR-10 | Приватность заявок | Аноним и обычный пользователь → `403`; staff → `200` | ✅ |
| FR-11 | Запрет изменения заявок через API | `PATCH`/`DELETE /api/bookings/{id}/` → `405` | ✅ |
| FR-12 | Токен-аутентификация | `POST /api/token/` выдаёт токен; `Authorization: Token …` даёт доступ staff | ✅ |
| FR-13 | Ограничение частоты | Превышение `BOOKING_THROTTLE_RATE` → `429` | ✅ |
| FR-14 | Health-check | `GET /api/health/` → `{"status": "ok", "database": "ok"}` | ✅ |
| FR-15 | Админка | Управление всеми 4 моделями, поиск, фильтры, `total_price`, `date_hierarchy` | ✅ |
| FR-16 | Конфигурация через env | `.env` (BOM, комментарии, кавычки), приоритет OS, fail-fast в проде | ✅ |

---

## 9. Нефункциональные требования

| Категория | Требование |
| --- | --- |
| Тесты | 14 тестов (`manage.py test`), покрывают все публичные эндпоинты, валидацию, права, токен, rate-limit, конфиг; зелёный прогон обязателен перед релизом |
| Миграции | Отсутствие незафиксированных изменений (`makemigrations --check --dry-run`), миграции обратно совместимы с данными |
| Производительность | `select_related` для FK в API и админке; индексы по часто фильтруемым полям; отсутствие N+1 |
| Совместимость | Python 3.12+, Django 6.x, DRF 3.18+; SQLite для dev, PostgreSQL для prod |
| Локализация | `LANGUAGE_CODE='ru-ru'`, `USE_TZ=True`, `TIME_ZONE='UTC'`; названия полей и сообщений на русском |
| Поддерживаемость | Разделение по файлам (`filters.py`, `permissions.py`, `serializers.py`), README + данное ТЗ |

---

## 10. Развёртывание

### Локально (dev)
```powershell
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py createsuperuser
.\venv\Scripts\python.exe manage.py runserver
```

### Продакшен (чек-лист)
1. PostgreSQL: создать БД и пользователя, пароль передать через env.
2. Задать `DJANGO_DEBUG=False`, уникальный `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, при необходимости `DJANGO_CSRF_TRUSTED_ORIGINS` и `BOOKING_THROTTLE_RATE`.
3. `pip install -r requirements.txt`, `manage.py migrate`, `manage.py collectstatic --noinput`, `manage.py check --deploy`.
4. Запуск WSGI (Gunicorn/Waitress) за Nginx с TLS и `X-Forwarded-Proto: https`.
5. Проверить: `GET /api/health/` → `200`, `/admin/` → логин, `POST /api/bookings/` → `201`, `GET /api/bookings/` анонимно → `403`.
6. Настроить регулярный бэкап БД и мониторинг ошибок (например, Sentry DSN тоже через env).

Полезные команды проверки:
```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py check --deploy
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe manage.py test
```

---

## 11. Покрытие ТЗ на текущий момент

- **Разделы 1–10:** реализованы полностью, включая тесты, миграции, документацию и безопасность.
- **Остаётся на усмотрение заказчика (бэклог, не входит в текущий объём):** см. раздел 12.

---

## 12. Бэклог (опциональные расширения)

| Задача | Зачем | Сложность |
| --- | --- | --- |
| Статус заявки (`new/confirmed/cancelled`) + действия в админке | Рабочий процесс менеджера, отчётность | S |
| Email-уведомление менеджеру и подтверждение гостю | Оперативность обработки заявок | M |
| Календарь занятости / лимит мест на дату | Исключение овербукинга | M |
| OpenAPI-схема (`drf-spectacular`) | Автодокументация и генерация клиентов | S |
| Пагинация для админского списка заявок | Рост объёма данных (публичный каталог пагинировать нельзя) | S |
| Локализация `ru` / `ky` / `en` через `django-modeltranslation` | Кыргызский сегмент | M |
| Перевод БД на PostgreSQL + `django-environ` | Продакшен-надёжность | M |
| CI (GitHub Actions: `check`, `test`, `makemigrations --check`) | Регрессионный контроль | S |

---

## 13. Краткий глоссарий

- **SECRET_KEY** — секретный ключ для подписи сессий, токенов сброса пароля и криптографических операций Django; должен быть случайным, длинным и недоступным посторонним.
- **`.env`** — локальный файл с переменными окружения, исключённый из Git; загружается автоматически при старте Django.
- **SessionAuthentication** — авторизация по cookie сессии (используется браузером/админкой, требует CSRF).
- **TokenAuthentication** — авторизация по заголовку `Authorization: Token <ключ>` (удобно для внешних клиентов).
- **ScopedRateThrottle** — ограничение частоты запросов по именованному scope (`booking`).
