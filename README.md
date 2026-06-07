# Incoming Webhook Manager

Отдельная версия проекта для приема входящих webhook, проверки подписи, обработки правил и отправки уведомлений через Slack, email или исходящий webhook.

## Что настроить

1. Создай отдельную базу данных PostgreSQL.

   Пример для локального запуска:

   ```sql11
   CREATE DATABASE incoming_webhooks;
   CREATE USER webhook_user WITH PASSWORD 'webhook_password';
   GRANT ALL PRIVILEGES ON DATABASE incoming_webhooks TO webhook_user;
   ```

2. Создай `.env` в корне проекта.

   Для локального запуска можно взять значения из `.env.example`.

   Для Docker Compose можно взять значения из `.env.docker.example`.

3. Обязательные переменные:

   ```env
   DB_HOST=localhost
   DB_PORT=5433
   DB_USER=webhook_user
   DB_PASS=webhook_password
   DB_NAME=incoming_webhooks
   ACCES_TOKEN_EXPIRE_MINUTES=60
   SECRET_KEY=change_me_to_a_long_random_string
   ALGORITHM=HS256
   API_PREFIX=/api/v1
   CELERY_BROKER_URL=redis://localhost:6380/0
   CELERY_RESULT_BACKEND=redis://localhost:6380/0
   ```

4. Для email дополнительно настрой SMTP:

   ```env
   SMTP_HOST=smtp.example.com
   SMTP_PORT=587
   SMTP_USER=sender@example.com
   SMTP_PASSWORD=password
   SMTP_FROM=sender@example.com
   SMTP_TLS=true
   ```

## Миграции

Для новой отдельной БД применяется одна начальная миграция:

```bash
alembic upgrade head
```

Она создает таблицы:

- `user`
- `webhook_endpoint`
- `event`
- `processing_rule`
- `notification_channel`
- `delivery_attempt`

## Локальный запуск

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8001
```

В отдельном терминале запусти worker:

```bash
celery -A app.celery_app.celery_app worker --loglevel=info --pool=solo
```

## Docker Compose

```bash
copy .env.docker.example .env
docker compose up --build
```

После запуска применить миграции:

```bash
docker compose exec api alembic upgrade head
```

API будет доступен на:

```text
http://localhost:8001/docs
```

Веб-интерфейс будет доступен на:

```text
http://localhost:8001/app
```

## Основной сценарий

Через веб-интерфейс:

1. Зарегистрируй пользователя или войди в существующий аккаунт.
2. Создай входную точку в разделе `Endpoints`.
3. Создай канал уведомлений в разделе `Каналы`.
4. Создай правило маршрутизации в разделе `Правила`.
5. Отправь подписанный тестовый webhook в разделе `Приемка`.
6. Проверь сохраненное событие в разделе `События`.
7. Проверь результат доставки в разделе `Доставки`.

Через API:

1. Зарегистрируй пользователя через `POST /reg`.
2. Получи JWT через `POST /login`.
3. Создай входную точку через `POST /api/v1/endpoints`.
4. Создай канал уведомлений через `POST /api/v1/notification-channels`.
5. Создай правило через `POST /api/v1/endpoints/{endpoint_id}/rules`.
6. Внешний сервис отправляет событие на:

   ```text
   POST /api/v1/webhooks/{endpoint_token}
   ```

7. Проект проверяет подпись, сохраняет событие, сразу отвечает клиенту и передает обработку в Celery.

## Подпись входящего webhook

Подпись считается через HMAC SHA-256 от raw body запроса.

Заголовок:

```text
X-Signature: sha256=<signature>
```

Префикс `sha256=` можно не указывать.

## Примеры config для каналов

Slack:

```json
{
  "webhook_url": "https://hooks.slack.com/services/..."
}
```

Email:

```json
{
  "to": "receiver@example.com",
  "subject": "New webhook event"
}
```

Outgoing webhook:

```json
{
  "url": "https://example.com/notify",
  "secret": "optional_secret"
}
```

## Операторы правил

```text
equals
not_equals
contains
not_contains
exists
not_exists
starts_with
ends_with
gt
gte
lt
lte
in
regex
```

Поля читаются через точечный путь:

```text
project.name
user.email
items.0.title
```

Шаблон сообщения тоже поддерживает такие пути:

```text
New event from {user.email}: {project.name}
```
