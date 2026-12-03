from uuid import UUID

from tests.conftest import Env, bearer

CSV = b"id,name\n1,ann\n2,bob\n"


async def create_dataset(env: Env, name: str = "Sales") -> dict[str, object]:
    response = await env.client.post(
        "/api/v1/datasets", json={"name": name, "description": "d"}, headers=bearer("analyst")
    )
    assert response.status_code == 201
    data: dict[str, object] = response.json()["data"]
    return data


async def upload_version(env: Env, dataset_id: str, csv: bytes = CSV) -> dict[str, object]:
    upload = await env.client.post(
        f"/api/v1/datasets/{dataset_id}/uploads",
        json={"filename": "data.csv", "content_type": "text/csv"},
        headers=bearer("analyst"),
    )
    assert upload.status_code == 201
    path = upload.json()["data"]["path"]
    await env.storage.upload(path, csv)
    response = await env.client.post(
        f"/api/v1/datasets/{dataset_id}/versions",
        json={"storage_path": path},
        headers=bearer("analyst"),
    )
    assert response.status_code == 201, response.text
    data: dict[str, object] = response.json()["data"]
    return data


async def test_create_returns_201_with_data_envelope(env: Env) -> None:
    dataset = await create_dataset(env)
    assert dataset["name"] == "Sales" and dataset["latest_version"] is None
    assert UUID(str(dataset["id"])) and dataset["created_by"] is not None


async def test_viewer_cannot_create_dataset_but_can_read(env: Env) -> None:
    denied = await env.client.post("/api/v1/datasets", json={"name": "x"}, headers=bearer("viewer"))
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "forbidden"
    listed = await env.client.get("/api/v1/datasets", headers=bearer("viewer"))
    assert listed.status_code == 200 and listed.json() == {"data": []}


async def test_duplicate_name_is_409_conflict(env: Env) -> None:
    await create_dataset(env)
    response = await env.client.post(
        "/api/v1/datasets", json={"name": "Sales"}, headers=bearer("admin")
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


async def test_invalid_body_is_422_validation_error(env: Env) -> None:
    response = await env.client.post("/api/v1/datasets", json={}, headers=bearer("analyst"))
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error" and "name" in error["message"]


async def test_unknown_dataset_is_404_and_bad_uuid_is_422(env: Env) -> None:
    missing = await env.client.get(f"/api/v1/datasets/{UUID(int=404)}", headers=bearer("admin"))
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "not_found"
    bad = await env.client.get("/api/v1/datasets/not-a-uuid", headers=bearer("admin"))
    assert bad.status_code == 422 and bad.json()["error"]["code"] == "validation_error"


async def test_only_csv_uploads_are_accepted(env: Env) -> None:
    dataset = await create_dataset(env)
    response = await env.client.post(
        f"/api/v1/datasets/{dataset['id']}/uploads",
        json={"filename": "data.xlsx", "content_type": "application/vnd.ms-excel"},
        headers=bearer("analyst"),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


async def test_full_upload_flow_creates_version_and_exposes_detail_preview_and_diff(
    env: Env,
) -> None:
    dataset = await create_dataset(env)
    dataset_id = str(dataset["id"])
    upload = await env.client.post(
        f"/api/v1/datasets/{dataset_id}/uploads",
        json={"filename": "data.csv", "content_type": "text/csv"},
        headers=bearer("analyst"),
    )
    signed = upload.json()["data"]
    assert signed["path"].startswith(f"raw/{dataset_id}/uploads/")
    assert signed["signed_url"] and signed["token"]

    v1 = await upload_version(env, dataset_id)
    assert v1["version"] == 1 and v1["stage"] == "raw" and v1["row_count"] == 2
    assert v1["parent_version_id"] is None and len(str(v1["checksum"])) == 64
    assert str(v1["storage_path"]) in env.storage.objects
    v2 = await upload_version(env, dataset_id, b"id,name,age\n1,ann,3\n")

    detail = await env.client.get(f"/api/v1/datasets/{dataset_id}", headers=bearer("viewer"))
    body = detail.json()["data"]
    assert body["latest_version"] == 2
    assert [v["version"] for v in body["versions"]] == [2, 1]

    versions = await env.client.get(
        f"/api/v1/datasets/{dataset_id}/versions", headers=bearer("viewer")
    )
    assert [v["version"] for v in versions.json()["data"]] == [2, 1]

    preview = await env.client.get(
        f"/api/v1/datasets/{dataset_id}/versions/{v1['id']}/preview?limit=1",
        headers=bearer("viewer"),
    )
    assert preview.json()["data"]["columns"] == ["id", "name"]
    assert len(preview.json()["data"]["rows"]) == 1

    diff = await env.client.get(
        f"/api/v1/datasets/{dataset_id}/versions/diff",
        params={"from_version_id": v1["id"], "to_version_id": v2["id"]},
        headers=bearer("viewer"),
    )
    diff_data = diff.json()["data"]
    assert [c["name"] for c in diff_data["added_columns"]] == ["age"]
    assert diff_data["row_count_delta"] == -1


async def test_preview_limit_is_bounded(env: Env) -> None:
    dataset = await create_dataset(env)
    version = await upload_version(env, str(dataset["id"]))
    response = await env.client.get(
        f"/api/v1/datasets/{dataset['id']}/versions/{version['id']}/preview?limit=501",
        headers=bearer("viewer"),
    )
    assert response.status_code == 422


async def test_create_version_for_missing_upload_is_404(env: Env) -> None:
    dataset = await create_dataset(env)
    response = await env.client.post(
        f"/api/v1/datasets/{dataset['id']}/versions",
        json={"storage_path": f"raw/{dataset['id']}/uploads/{UUID(int=5)}.csv"},
        headers=bearer("analyst"),
    )
    assert response.status_code == 404


async def test_viewer_cannot_create_versions(env: Env) -> None:
    dataset = await create_dataset(env)
    response = await env.client.post(
        f"/api/v1/datasets/{dataset['id']}/uploads",
        json={"filename": "a.csv", "content_type": "text/csv"},
        headers=bearer("viewer"),
    )
    assert response.status_code == 403
