from typing import Any

from receipt_media.models import AssetJobEvent
from receipt_media.receipt_sender import process_job_event


class RecordingClient:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []
        self.lookups: list[str] = []

    def send_email(self, **request: Any) -> dict[str, Any]:
        self.sent.append(request)
        return {"message_id": "msg-9001"}

    def get_email(self, message_id: str) -> dict[str, Any]:
        self.lookups.append(message_id)
        return {"message_id": message_id, "status": "queued"}


def job(status: str) -> AssetJobEvent:
    return AssetJobEvent(
        asset_id="asset-2048",
        job_id="transcode-731",
        order_id="order-1054",
        creator_email="creator@example.com",
        title="Launch film master",
        amount_cents=4900,
        status=status,
    )


def test_processing_job_defers_receipt() -> None:
    client = RecordingClient()

    result = process_job_event(job("processing"), client)  # type: ignore[arg-type]

    assert result.action == "deferred"
    assert client.sent == []
    assert client.lookups == []


def test_completed_job_sends_receipt_then_reads_delivery() -> None:
    client = RecordingClient()

    result = process_job_event(job("completed"), client)  # type: ignore[arg-type]

    assert result.action == "receipt_sent"
    assert result.message_id == "msg-9001"
    assert client.sent[0]["idempotency_key"] == "receipt:order-1054:transcode-731"
    assert client.lookups == ["msg-9001"]

