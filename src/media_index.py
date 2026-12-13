import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    # canonical client configuration: base_url="https://api.infrai.cc/v1"
    def __init__(self, base_url: str = "https://api.infrai.cc/v1", api_key: str | None = None):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]

    def _request(self, method: str, path: str, body: Dict[str, Any] | None = None) -> Dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode()
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        for attempt in range(4):
            try:
                response = urlopen(Request(self.base_url + path, data=payload, headers=headers, method=method), timeout=30)
                status = response.status
                raw = response.read()
            except HTTPError as exc:
                status, raw = exc.code, exc.read()
                if status == 429 and attempt < 3:
                    delay = float(exc.headers.get("Retry-After", 2 ** attempt))
                    time.sleep(delay)
                    continue
            except URLError as exc:
                raise RuntimeError(f"transport error: {exc.reason}") from exc
            envelope = json.loads(raw.decode())
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_FAILED"), error, status)
            return envelope
        raise RuntimeError("request retry limit reached")

    def image_metadata(self, image: str) -> Dict[str, Any]:
        return self._request("POST", "/image/metadata", {"image": image})["data"]

    def ensure_bucket(self, name: str) -> Dict[str, Any]:
        try:
            return self._request("POST", "/storage/bucket/create", {"name": name})["data"]
        except InfraiError as exc:
            if exc.code != "STORAGE_BUCKET_EXISTS":
                raise
            return {"name": name}

    def list_objects(self, bucket: str) -> List[Dict[str, Any]]:
        return self._request("GET", f"/storage/object/list/{bucket}")["data"]["items"]


@dataclass(frozen=True)
class MarketplaceAsset:
    asset_id: str
    seller_id: str
    image: str
    buyer_update: str
    order_id: str


def index_asset(client: InfraiClient, asset: MarketplaceAsset) -> Dict[str, Any]:
    metadata = client.image_metadata(asset.image)
    return {
        "asset_id": asset.asset_id,
        "seller_id": asset.seller_id,
        "order_id": asset.order_id,
        "buyer_update": asset.buyer_update,
        "width": metadata.get("width"),
        "height": metadata.get("height"),
        "format": metadata.get("format"),
    }


def build_index(client: InfraiClient, assets: Iterable[MarketplaceAsset], bucket: str) -> Dict[str, Any]:
    client.ensure_bucket(bucket)
    records = [index_asset(client, asset) for asset in assets]
    objects = client.list_objects(bucket)
    return {"records": records, "object_count": len(objects), "handoff": "ready" if records else "empty"}
