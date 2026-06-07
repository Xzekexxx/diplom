from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import get_current_user
from app.db.models.webhook import ProcessingRule, WebhookEndpoint
from app.db.session import get_session
from app.schemas.rule import ProcessingRuleCreate, ProcessingRuleOut, ProcessingRuleUpdate, RuleTestIn, RuleTestOut
from app.schemas.user import Users
from app.services.rule_engine import evaluate

settings = get_settings()
rule = APIRouter(prefix=settings.API_PREFIX, tags=["rules"])


async def _get_user_endpoint(endpoint_id: int, user_id: int, db: AsyncSession) -> WebhookEndpoint:
    endpoint = (
        await db.execute(
            select(WebhookEndpoint).where(
                WebhookEndpoint.id == endpoint_id,
                WebhookEndpoint.user_id == user_id,
            )
        )
    ).scalar_one_or_none()

    if not endpoint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Endpoint not found")

    return endpoint


@rule.post("/endpoints/{endpoint_id}/rules", response_model=ProcessingRuleOut)
async def create_rule(
    endpoint_id: int,
    rule_data: ProcessingRuleCreate,
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    await _get_user_endpoint(endpoint_id, user.id, db)

    new_rule = ProcessingRule(
        endpoint_id=endpoint_id,
        name=rule_data.name,
        field=rule_data.field,
        operator=rule_data.operator,
        value=rule_data.value,
        notify_channel_ids=rule_data.notify_channel_ids,
        message_template=rule_data.message_template,
        is_active=rule_data.is_active,
    )

    db.add(new_rule)
    await db.commit()
    await db.refresh(new_rule)

    return new_rule


@rule.get("/endpoints/{endpoint_id}/rules", response_model=list[ProcessingRuleOut])
async def list_rules(
    endpoint_id: int,
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    await _get_user_endpoint(endpoint_id, user.id, db)

    rules = (
        await db.execute(
            select(ProcessingRule)
            .where(ProcessingRule.endpoint_id == endpoint_id)
            .order_by(ProcessingRule.id.desc())
        )
    ).scalars().all()

    return rules


@rule.put("/rules/{rule_id}", response_model=ProcessingRuleOut)
async def update_rule(
    rule_id: int,
    rule_data: ProcessingRuleUpdate,
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    current_rule = (
        await db.execute(
            select(ProcessingRule)
            .join(WebhookEndpoint)
            .where(
                ProcessingRule.id == rule_id,
                WebhookEndpoint.user_id == user.id,
            )
        )
    ).scalar_one_or_none()

    if not current_rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")

    for key, value in rule_data.model_dump(exclude_unset=True).items():
        setattr(current_rule, key, value)

    await db.commit()
    await db.refresh(current_rule)

    return current_rule


@rule.delete("/rules/{rule_id}")
async def delete_rule(
    rule_id: int,
    user: Annotated[Users, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_session)],
):
    current_rule = (
        await db.execute(
            select(ProcessingRule)
            .join(WebhookEndpoint)
            .where(
                ProcessingRule.id == rule_id,
                WebhookEndpoint.user_id == user.id,
            )
        )
    ).scalar_one_or_none()

    if not current_rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")

    await db.delete(current_rule)
    await db.commit()

    return {"message": "rule deleted"}


@rule.post("/rules/test", response_model=RuleTestOut)
async def test_rule(rule_data: RuleTestIn):
    matched, actual_value = evaluate(
        rule_data.payload,
        rule_data.field,
        rule_data.operator,
        rule_data.value,
    )

    return RuleTestOut(matched=matched, actual_value=actual_value)

