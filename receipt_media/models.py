from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field


class AssetJobEvent(BaseModel):
    asset_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    order_id: str = Field(min_length=1)
    creator_email: EmailStr
    title: str = Field(min_length=1)
    amount_cents: int = Field(ge=0)
    status: Literal["ingested", "processing", "completed", "failed"]


class DeliveryResult(BaseModel):
    asset_id: str
    job_id: str
    action: Literal["deferred", "receipt_sent"]
    message_id: str | None = None
    delivery: dict[str, Any] | None = None

