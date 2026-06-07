import asyncio

from sqlalchemy import select

from app.celery_app import celery_app
from app.db.models.webhook import DeliveryAttempt, Event, NotificationChannel, ProcessingRule
from app.db.session import async_session_maker, engine
from app.services.notifications.dispatcher import send_notification
from app.services.rule_engine import evaluate, render_message


@celery_app.task(name="process_webhook_event")
def process_webhook_event(event_id: int) -> None:
    asyncio.run(_run_process_webhook_event(event_id))


async def process_webhook_event_inline(event_id: int) -> None:
    await _process_webhook_event(event_id)


async def _run_process_webhook_event(event_id: int) -> None:
    try:
        await _process_webhook_event(event_id)
    finally:
        await engine.dispose()


async def _process_webhook_event(event_id: int) -> None:
    async with async_session_maker() as db:
        event = await db.get(Event, event_id)

        if not event:
            return

        event.status = "processing"
        await db.commit()

        rules = (
            await db.execute(
                select(ProcessingRule).where(
                    ProcessingRule.endpoint_id == event.endpoint_id,
                    ProcessingRule.is_active.is_(True),
                )
            )
        ).scalars().all()

        try:
            for rule in rules:
                matched, _ = evaluate(event.payload, rule.field, rule.operator, rule.value)

                if not matched:
                    continue

                message = render_message(rule.message_template, event.payload)
                channels = (
                    await db.execute(
                        select(NotificationChannel).where(
                            NotificationChannel.id.in_(rule.notify_channel_ids),
                            NotificationChannel.user_id == event.user_id,
                            NotificationChannel.is_active.is_(True),
                        )
                    )
                ).scalars().all()

                for channel in channels:
                    status, response_code, response_body, error_message = await send_notification(
                        channel.channel_type,
                        channel.config,
                        message,
                        event.payload,
                    )

                    db.add(
                        DeliveryAttempt(
                            event_id=event.id,
                            notification_channel_id=channel.id,
                            rule_id=rule.id,
                            status=status,
                            response_code=response_code,
                            response_body=response_body,
                            error_message=error_message,
                        )
                    )

            event.status = "processed"
            event.error_message = None
            await db.commit()
        except Exception as exc:
            event.status = "failed"
            event.error_message = str(exc)
            await db.commit()
            raise
