from html import escape

from .infrai_client import InfraiClient
from .models import AssetJobEvent, DeliveryResult


def process_job_event(event: AssetJobEvent, client: InfraiClient) -> DeliveryResult:
    if event.status != "completed":
        return DeliveryResult(
            asset_id=event.asset_id, job_id=event.job_id, action="deferred"
        )

    amount = f"${event.amount_cents / 100:.2f}"
    html = (
        f"<h1>Media order {escape(event.order_id)}</h1>"
        f"<p>{escape(event.title)} is processed and ready for creator delivery.</p>"
        f"<p>Receipt total: <strong>{amount}</strong></p>"
        f"<p>Asset: {escape(event.asset_id)} | Job: {escape(event.job_id)}</p>"
    )
    sent = client.send_email(
        to=str(event.creator_email),
        subject=f"Receipt for media order {event.order_id}",
        html=html,
        idempotency_key=f"receipt:{event.order_id}:{event.job_id}",
    )
    message_id = str(sent["message_id"])
    delivery = client.get_email(message_id)
    return DeliveryResult(
        asset_id=event.asset_id,
        job_id=event.job_id,
        action="receipt_sent",
        message_id=message_id,
        delivery=delivery,
    )

