from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import get_current_user
from app.db.models.webhook import Event
from app.db.session import get_session
from app.schemas.event import EventOut
from app.schemas.user import Users

settings = get_settings()
event = APIRouter(prefix=settings.API_PREFIX, tags=["events"])


@event.get("/events", response_model=list[EventOut])
async def list_events(
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    events = (
        await db.execute(
            select(Event)
            .where(Event.user_id == user.id)
            .order_by(Event.id.desc())
        )
    ).scalars().all()

    return events

