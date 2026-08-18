import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .infrai_client import InfraiClient, InfraiError
from .models import AssetJobEvent, DeliveryResult
from .receipt_sender import process_job_event

app = FastAPI(title="Media receipt delivery")


@app.exception_handler(InfraiError)
async def infrai_error_handler(request: Request, exc: InfraiError) -> JSONResponse:
    del request
    status = exc.status_code if 400 <= exc.status_code < 500 else 502
    return JSONResponse(status_code=status, content={"error": exc.detail})


@app.post("/jobs/events", response_model=DeliveryResult)
def receive_job_event(event: AssetJobEvent) -> DeliveryResult:
    api_key = os.environ["INFRAI_API_KEY"]
    return process_job_event(event, InfraiClient(api_key))

