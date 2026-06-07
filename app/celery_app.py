from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "webhook_manager_incoming",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.imports = ("app.tasks.process_webhook",)
