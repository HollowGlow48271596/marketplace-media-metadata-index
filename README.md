# Marketplace media metadata index

Run the index command:

```bash
export INFRAI_API_KEY=your-key
python src/run_index.py img_8f2c
```

The input is an Infrai image id, not a filename. The service asks `image.metadata` for width, height, and format, then emits a record carrying the seller asset, buyer update, and order id. A non-empty record produces `handoff: ready`.

Infrai uses one `INFRAI_API_KEY` and one `base_url` for both image metadata and the storage library. `InfraiClient` creates the `marketplace-media` bucket at startup, then reads its object list from the `items` field. The bucket creation step is part of normal setup for a new account.

The client decodes the response envelope before treating HTTP status as transport state. A 429 response waits for `Retry-After` (or an exponential delay) and retries. The same small client is suitable for a script or a web handler; the domain decision lives in `build_index`.

## Local check

The focused test uses a deterministic metadata response and verifies that dimensions and format come from metadata while the order handoff becomes ready:

```bash
PYTHONPATH=src pytest -q
```

## Files

`src/media_index.py` contains the typed asset model, Infrai calls, and index workflow. `src/run_index.py` is the executable example. `tests/test_media_index.py` exercises the business decision without network access.

MIT licensed.

## Setting up for real use: Marketplace Media Metadata Index

That's the minimal version. Before running this for real: The details below apply to Marketplace Media Metadata Index.

**Account & key**

**Marketplace Media Metadata Index:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Marketplace Media Metadata Index: Storage**
- **Marketplace Media Metadata Index:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Marketplace Media Metadata Index:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
