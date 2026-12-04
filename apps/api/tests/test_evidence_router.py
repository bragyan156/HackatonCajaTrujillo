from typing import Any
from uuid import UUID

from tests.conftest import Env, bearer

ANALYST = bearer("analyst")
VIEWER = bearer("viewer")

REVIEWED = {
    "document_type": "receipt",
    "document_date": "2026-01-05",
    "currency": "PEN",
    "total": 50.5,
    "entries": [
        {"description": "Venta", "amount": 50.5, "movement": "income"},
        {
            "description": "Bolsas",
            "amount": "4.20",
            "movement": "expense",
            "entry_date": "2026-01-06",
        },
    ],
}


async def upload(env: Env, filename: str = "foto.jpg") -> str:
    response = await env.client.post(
        "/api/v1/evidence/uploads", json={"filename": filename}, headers=ANALYST
    )
    assert response.status_code == 201, response.text
    path: str = response.json()["data"]["path"]
    env.storage.objects[path] = b"image"
    return path


async def create(env: Env, option: str, client: str = "C-1", **extra: Any) -> dict[str, Any]:
    body = {"storage_path": await upload(env), "client_code": client, **extra}
    response = await env.client.post(f"/api/v1/evidence/{option}", json=body, headers=ANALYST)
    assert response.status_code == (201 if option == "photos" else 202), response.text
    data: dict[str, Any] = response.json()["data"]
    return data


async def test_upload_url_only_for_writers_and_images(env: Env) -> None:
    ok = await env.client.post(
        "/api/v1/evidence/uploads", json={"filename": "boleta.png"}, headers=ANALYST
    )
    assert ok.status_code == 201
    assert ok.json()["data"]["path"].startswith("evidence/uploads/")
    pdf = await env.client.post(
        "/api/v1/evidence/uploads", json={"filename": "boleta.pdf"}, headers=ANALYST
    )
    assert pdf.status_code == 422 and pdf.json()["error"]["code"] == "validation_error"
    denied = await env.client.post(
        "/api/v1/evidence/uploads", json={"filename": "a.jpg"}, headers=VIEWER
    )
    assert denied.status_code == 403
    anonymous = await env.client.post("/api/v1/evidence/uploads", json={"filename": "a.jpg"})
    assert anonymous.status_code == 401


async def test_photo_option_stores_visual_evidence(env: Env) -> None:
    photo = await create(env, "photos", description="Fachada del negocio")
    assert photo["kind"] == "photo" and photo["status"] == "stored"
    assert photo["job_id"] is None and photo["extraction"] is None
    assert photo["content_type"] == "image/jpeg"
    image = await env.client.get(f"/api/v1/evidence/{photo['id']}/image-url", headers=VIEWER)
    assert image.status_code == 200 and image.json()["data"]["expires_in"] == 600


async def test_document_option_returns_202_with_a_job_to_poll(env: Env) -> None:
    doc = await create(env, "documents")
    assert doc["kind"] == "document" and doc["status"] == "queued"
    job = await env.client.get(f"/api/v1/jobs/{doc['job_id']}", headers=VIEWER)
    assert job.status_code == 200 and job.json()["data"]["type"] == "image_extraction"


async def test_reusing_an_upload_is_a_conflict_and_missing_uploads_are_not_found(
    env: Env,
) -> None:
    path = await upload(env)
    body = {"storage_path": path, "client_code": "C-1"}
    first = await env.client.post("/api/v1/evidence/photos", json=body, headers=ANALYST)
    assert first.status_code == 201
    again = await env.client.post("/api/v1/evidence/documents", json=body, headers=ANALYST)
    assert again.status_code == 409
    missing = await env.client.post(
        "/api/v1/evidence/photos",
        json={"storage_path": f"evidence/uploads/{UUID(int=5)}.jpg", "client_code": "C"},
        headers=ANALYST,
    )
    assert missing.status_code == 404


async def test_review_confirm_and_manager_summary(env: Env) -> None:
    doc = await create(env, "documents", client="C-9")
    await create(env, "photos", client="C-9")
    await env.container.evidence_service.execute_extraction(UUID(doc["job_id"]))

    extracted = (await env.client.get(f"/api/v1/evidence/{doc['id']}", headers=VIEWER)).json()
    assert extracted["data"]["status"] == "needs_review"
    assert extracted["data"]["extraction"]["income_total"] == 150.5

    url = f"/api/v1/evidence/{doc['id']}"
    denied = await env.client.put(f"{url}/extraction", json=REVIEWED, headers=VIEWER)
    assert denied.status_code == 403
    corrected = await env.client.put(f"{url}/extraction", json=REVIEWED, headers=ANALYST)
    assert corrected.status_code == 200, corrected.text
    data = corrected.json()["data"]["extraction"]
    assert data["income_total"] == 50.5 and data["expense_total"] == 4.2
    assert data["confidence"] == "high" and data["entries"][1]["amount"] == 4.2

    pending = (await env.client.get("/api/v1/evidence/summary", headers=VIEWER)).json()["data"]
    assert pending["confirmed_documents"] == 0 and pending["pending_review"] == 1

    confirmed = await env.client.post(f"{url}/confirm", headers=ANALYST)
    assert confirmed.status_code == 200 and confirmed.json()["data"]["status"] == "confirmed"
    twice = await env.client.post(f"{url}/confirm", headers=ANALYST)
    assert twice.status_code == 409

    summary = await env.client.get(
        "/api/v1/evidence/summary", params={"client_code": "C-9"}, headers=VIEWER
    )
    assert summary.status_code == 200
    assert summary.json()["data"] == {
        "confirmed_documents": 1,
        "pending_review": 0,
        "photos": 1,
        "income_total": 50.5,
        "expense_total": 4.2,
        "net": 46.3,
        "currencies": ["PEN"],
        "by_date": [
            {"day": "2026-01-05", "income": 50.5, "expense": 0.0},
            {"day": "2026-01-06", "income": 0.0, "expense": 4.2},
        ],
        "by_document_type": [
            {"document_type": "receipt", "document_count": 1, "income": 50.5, "expense": 4.2}
        ],
    }


async def test_invalid_corrections_are_rejected(env: Env) -> None:
    doc = await create(env, "documents")
    url = f"/api/v1/evidence/{doc['id']}/extraction"
    negative = {**REVIEWED, "entries": [{"description": "x", "amount": -1, "movement": "income"}]}
    assert (await env.client.put(url, json=negative, headers=ANALYST)).status_code == 422
    bad_currency = {**REVIEWED, "currency": "soles"}
    assert (await env.client.put(url, json=bad_currency, headers=ANALYST)).status_code == 422
    # Still queued: nothing to correct yet.
    assert (await env.client.put(url, json=REVIEWED, headers=ANALYST)).status_code == 409


async def test_list_filters_by_client_and_kind(env: Env) -> None:
    photo = await create(env, "photos", client="A")
    doc = await create(env, "documents", client="B")
    listed = await env.client.get("/api/v1/evidence", headers=VIEWER)
    assert {e["id"] for e in listed.json()["data"]} == {photo["id"], doc["id"]}
    by_client = await env.client.get(
        "/api/v1/evidence", params={"client_code": "B"}, headers=VIEWER
    )
    assert [e["id"] for e in by_client.json()["data"]] == [doc["id"]]
    by_kind = await env.client.get("/api/v1/evidence", params={"kind": "photo"}, headers=VIEWER)
    assert [e["id"] for e in by_kind.json()["data"]] == [photo["id"]]
    unknown = await env.client.get(f"/api/v1/evidence/{UUID(int=404)}", headers=VIEWER)
    assert unknown.status_code == 404
