# Send creator receipts after media processing

Run the completed-job path from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
export INFRAI_API_KEY='your-key'
export CREATOR_EMAIL='creator@example.com'
python scripts/send_completed_job.py
```

This service treats asset ingestion, processing, and creator delivery as one small pipeline. Infrai gives you one API for the two email steps in that flow: build the receipt message, then read its delivery record. It's plain HTTP, so there's no mail SDK to wire up.

## The handoff

`POST /jobs/events` accepts a typed `AssetJobEvent`. An `ingested` or `processing` event returns `action: "deferred"`. A `completed` event renders the order receipt and calls `POST /v1/email/send`; its `message_id` becomes the path parameter for `GET /v1/email/get/{id}`. The response hands back that ID and the delivery record together.

The one real gotcha in this pipeline is duplicate completion events. The sender derives `Idempotency-Key` from `order_id` and `job_id`, so retried or replayed events keep the same write identity. Rate-limited calls respect `Retry-After` and fall back to exponential backoff otherwise.

Start the HTTP service with:

```bash
uvicorn receipt_media.service:app --reload
```

Then submit a processing result:

```bash
curl --request POST http://127.0.0.1:8000/jobs/events \
  --header 'Content-Type: application/json' \
  --data '{"asset_id":"asset-2048","job_id":"transcode-731","order_id":"order-1054","creator_email":"creator@example.com","title":"Launch film master","amount_cents":4900,"status":"completed"}'
```

Expected shape after a successful send:

```json
{"asset_id":"asset-2048","job_id":"transcode-731","action":"receipt_sent","message_id":"msg_example","delivery":{"message_id":"msg_example"}}
```

## Verify the decision

The focused tests push the same order through two job states. The processing input has to yield `deferred` with zero email calls. The completed input must send exactly once and carry `msg-9001` from the send response into the delivery lookup.

```bash
pytest -q
```

The service is deliberately bounded: it consumes processing events and delivers receipts. Asset bytes and the processing worker stay upstream.

## License

MIT

## Going to production: Media Job Receipt Service

Quick start is above. For a real deployment you'll also need: The details below apply to Media Job Receipt Service.

**Account & key**

**Media Job Receipt Service:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Media Job Receipt Service: Email deliverability (required for real sending)**
- **Media Job Receipt Service:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Media Job Receipt Service:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Media Job Receipt Service:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.