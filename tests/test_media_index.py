import pytest

from media_index import InfraiClient, InfraiError, MarketplaceAsset, build_index, index_asset


class FakeClient:
    def __init__(self):
        self.bucket_created = None

    def ensure_bucket(self, name):
        self.bucket_created = name
        return {"name": name}

    def image_metadata(self, image):
        return {"width": 1200, "height": 800, "format": "jpeg"}

    def list_objects(self, bucket):
        return [{"key": "asset-104.json"}]


def test_index_uses_metadata_and_marks_handoff_ready():
    client = FakeClient()
    asset = MarketplaceAsset("asset-104", "seller-22", "opaque-image-id", "approved", "order-9001")
    result = build_index(client, [asset], "marketplace-media")
    assert client.bucket_created == "marketplace-media"
    assert result["records"][0]["width"] == 1200
    assert result["records"][0]["format"] == "jpeg"
    assert result["handoff"] == "ready"


def test_build_index_continues_when_bucket_already_exists(monkeypatch):
    client = InfraiClient(api_key="test-key")

    def request(method, path, body=None):
        if path == "/storage/bucket/create":
            assert body == {"name": "marketplace-media"}
            raise InfraiError("STORAGE_BUCKET_EXISTS", {}, 409)
        if path == "/image/metadata":
            return {"data": {"width": 1200, "height": 800, "format": "jpeg"}}
        assert path == "/storage/object/list/marketplace-media"
        return {"data": {"items": []}}

    monkeypatch.setattr(client, "_request", request)
    asset = MarketplaceAsset("asset-104", "seller-22", "image-id", "approved", "order-9001")
    result = build_index(client, [asset], "marketplace-media")
    assert result["handoff"] == "ready"
    assert result["records"][0]["width"] == 1200
    assert result["object_count"] == 0


@pytest.mark.parametrize("code", ["UNAUTHORIZED", "STORAGE_BUCKET_NAME_TAKEN", "INTERNAL_ERROR"])
def test_ensure_bucket_propagates_other_errors(monkeypatch, code):
    client = InfraiClient(api_key="test-key")
    error = InfraiError(code, {}, 409)

    def request(*args, **kwargs):
        raise error

    monkeypatch.setattr(client, "_request", request)
    with pytest.raises(InfraiError) as caught:
        client.ensure_bucket("marketplace-media")
    assert caught.value is error
