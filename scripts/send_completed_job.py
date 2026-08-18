import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from receipt_media.infrai_client import InfraiClient
from receipt_media.models import AssetJobEvent
from receipt_media.receipt_sender import process_job_event


event = AssetJobEvent(
    asset_id="asset-2048",
    job_id="transcode-731",
    order_id="order-1054",
    creator_email=os.environ["CREATOR_EMAIL"],
    title="Launch film master",
    amount_cents=4900,
    status="completed",
)
result = process_job_event(event, InfraiClient(os.environ["INFRAI_API_KEY"]))
print(result.model_dump_json(indent=2))
