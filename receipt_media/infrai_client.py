import json
import time
from collections.abc import Callable
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(Exception):
    def __init__(self, code: str, detail: dict[str, Any], status_code: int):
        super().__init__(code)
        self.code = code
        self.detail = detail
        self.status_code = status_code


class InfraiClient:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.infrai.cc",
        sleep: Callable[[float], None] = time.sleep,
        max_attempts: int = 3,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.sleep = sleep
        self.max_attempts = max_attempts

    def send_email(
        self, *, to: str, subject: str, html: str, idempotency_key: str
    ) -> dict[str, Any]:
        return self._request(
            method="POST",
            path="/v1/email/send",
            body={"to": to, "subject": subject, "html": html},
            idempotency_key=idempotency_key,
        )

    def get_email(self, message_id: str) -> dict[str, Any]:
        return self._request(method="GET", path=f"/v1/email/get/{message_id}")

    def _request(
        self,
        *,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        payload = json.dumps(body).encode() if body is not None else None
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
        }
        if body is not None:
            headers["Content-Type"] = "application/json"
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key

        for attempt in range(self.max_attempts):
            request = Request(
                f"{self.base_url}{path}", data=payload, headers=headers, method=method
            )
            try:
                with urlopen(request) as response:
                    return self._decode(response.read(), response.status)
            except HTTPError as exc:
                raw = exc.read()
                if exc.code == 429 and attempt + 1 < self.max_attempts:
                    retry_after = exc.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else float(2**attempt)
                    self.sleep(delay)
                    continue
                return self._decode(raw, exc.code)
            except URLError as exc:
                raise ConnectionError("Infrai request could not be completed") from exc
        raise RuntimeError("retry loop exhausted")

    @staticmethod
    def _decode(raw: bytes, status_code: int) -> dict[str, Any]:
        try:
            envelope = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ConnectionError("Infrai returned a non-JSON response") from exc
        if not envelope.get("ok"):
            detail = envelope.get("error") or {"message": "request rejected"}
            raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, status_code)
        data = envelope.get("data")
        if not isinstance(data, dict):
            raise ConnectionError("Infrai response data must be an object")
        return data

