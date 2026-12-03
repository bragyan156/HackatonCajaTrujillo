from uuid import UUID

from core.modules.dataset import DatasetVersion
from core.testing import SAMPLE_CSV
from tests.conftest import Env, bearer

ANALYST = bearer("analyst")
VIEWER = bearer("viewer")


async def make_source(env: Env, name: str = "src") -> dict[str, object]:
    response = await env.client.post(
        "/api/v1/sources",
        json={
            "name": name,
            "type": "api",
            "config": {"url": "http://x"},
            "credentials": {"k": "secret"},
        },
        headers=ANALYST,
    )
    assert response.status_code == 201, response.text
    data: dict[str, object] = response.json()["data"]
    return data


async def make_dataset(env: Env, name: str = "ds") -> str:
    response = await env.client.post("/api/v1/datasets", json={"name": name}, headers=ANALYST)
    return str(response.json()["data"]["id"])


async def make_version(env: Env) -> DatasetVersion:
    dataset_id = UUID(await make_dataset(env))
    return await env.container.dataset_version_service.register_csv(dataset_id, SAMPLE_CSV)


# --- sources
async def test_sources_never_return_credentials_and_enforce_roles(env: Env) -> None:
    source = await make_source(env)
    assert source["has_credentials"] is True
    assert "credentials" not in source and "secret" not in str(source)
    listed = await env.client.get("/api/v1/sources", headers=VIEWER)
    assert listed.status_code == 200 and "secret" not in listed.text
    assert [s["name"] for s in listed.json()["data"]] == ["src"]
    denied = await env.client.post(
        "/api/v1/sources", json={"name": "z", "type": "file", "config": {}}, headers=VIEWER
    )
    assert denied.status_code == 403
    duplicate = await env.client.post(
        "/api/v1/sources", json={"name": "src", "type": "file", "config": {}}, headers=ANALYST
    )
    assert duplicate.status_code == 409 and duplicate.json()["error"]["code"] == "conflict"
    invalid = await env.client.post(
        "/api/v1/sources", json={"name": "q", "type": "ftp"}, headers=ANALYST
    )
    assert invalid.status_code == 422


# --- extraction
async def test_start_extraction_returns_202_with_job_id_and_lists_runs(env: Env) -> None:
    source = await make_source(env)
    dataset_id = await make_dataset(env)
    response = await env.client.post(
        "/api/v1/extractions",
        json={"source_id": source["id"], "dataset_id": dataset_id},
        headers=ANALYST,
    )
    assert response.status_code == 202
    job_id = response.json()["data"]["job_id"]
    job = await env.client.get(f"/api/v1/jobs/{job_id}", headers=VIEWER)
    assert job.json()["data"]["type"] == "extraction" and job.json()["data"]["status"] == "queued"
    runs = (await env.client.get("/api/v1/extractions", headers=VIEWER)).json()["data"]
    assert runs[0]["job_id"] == job_id and runs[0]["status"] == "queued"
    missing = await env.client.post(
        "/api/v1/extractions",
        json={"source_id": str(UUID(int=404)), "dataset_id": dataset_id},
        headers=ANALYST,
    )
    assert missing.status_code == 404
    forbidden = await env.client.post(
        "/api/v1/extractions",
        json={"source_id": source["id"], "dataset_id": dataset_id},
        headers=VIEWER,
    )
    assert forbidden.status_code == 403


# --- cleaning
async def test_cleaning_pipelines_and_runs(env: Env) -> None:
    version = await make_version(env)
    created = await env.client.post(
        "/api/v1/cleaning/pipelines",
        json={
            "name": "p",
            "dataset_id": str(version.dataset_id),
            "steps": [{"type": "dedupe", "params": {}}],
        },
        headers=ANALYST,
    )
    assert created.status_code == 201
    pipeline = created.json()["data"]
    assert pipeline["steps"] == [{"type": "dedupe", "params": {}}]
    again = await env.client.post(
        "/api/v1/cleaning/pipelines",
        json={"name": "p", "dataset_id": str(version.dataset_id), "steps": []},
        headers=ANALYST,
    )
    assert again.status_code == 409
    bad_step = await env.client.post(
        "/api/v1/cleaning/pipelines",
        json={"name": "q", "dataset_id": str(version.dataset_id), "steps": [{"type": "magic"}]},
        headers=ANALYST,
    )
    assert bad_step.status_code == 422
    listed = await env.client.get(
        f"/api/v1/cleaning/pipelines?dataset_id={version.dataset_id}", headers=VIEWER
    )
    assert [p["id"] for p in listed.json()["data"]] == [pipeline["id"]]

    run = await env.client.post(
        "/api/v1/cleaning/runs",
        json={"pipeline_id": pipeline["id"], "dataset_version_id": str(version.id)},
        headers=ANALYST,
    )
    assert run.status_code == 202 and "job_id" in run.json()["data"]
    runs = await env.client.get("/api/v1/cleaning/runs", headers=VIEWER)
    assert runs.json()["data"][0]["status"] == "queued"


# --- training
async def test_start_training_returns_202_and_validates_target(env: Env) -> None:
    version = await make_version(env)
    body = {
        "dataset_version_id": str(version.id),
        "target_column": "label",
        "algorithm": "random_forest",
        "hyperparameters": {"n_estimators": 10},
    }
    response = await env.client.post("/api/v1/training/jobs", json=body, headers=ANALYST)
    assert response.status_code == 202 and "job_id" in response.json()["data"]
    jobs = (await env.client.get("/api/v1/training/jobs", headers=VIEWER)).json()["data"]
    assert jobs[0]["algorithm"] == "random_forest" and jobs[0]["metrics"] is None
    unknown_column = await env.client.post(
        "/api/v1/training/jobs", json={**body, "target_column": "nope"}, headers=ANALYST
    )
    assert unknown_column.status_code == 422
    bad_algorithm = await env.client.post(
        "/api/v1/training/jobs", json={**body, "algorithm": "svm"}, headers=ANALYST
    )
    assert bad_algorithm.status_code == 422
    forbidden = await env.client.post("/api/v1/training/jobs", json=body, headers=VIEWER)
    assert forbidden.status_code == 403


# --- models and inference
async def register_model(env: Env, count: int = 2) -> UUID:
    registry = env.container.model_registry_service
    model_id = None
    for n in range(count):
        version = await registry.register_version(
            model_name="m",
            algorithm="random_forest",
            artifact=f"v{n}".encode(),
            metrics={"r2": 1.0},
        )
        model_id = version.model_id
    assert model_id is not None
    return model_id


async def test_models_list_promote_and_archive(env: Env) -> None:
    model_id = await register_model(env)
    listed = (await env.client.get("/api/v1/models", headers=VIEWER)).json()["data"]
    assert [v["version"] for v in listed[0]["versions"]] == [2, 1]
    assert {v["stage"] for v in listed[0]["versions"]} == {"staging"}

    base = f"/api/v1/models/{model_id}/versions"
    first = await env.client.post(f"{base}/1/promote", headers=ANALYST)
    assert first.status_code == 200 and first.json()["data"]["stage"] == "production"
    await env.client.post(f"{base}/2/promote", headers=ANALYST)
    stages = {
        v["version"]: v["stage"]
        for v in (await env.client.get("/api/v1/models", headers=VIEWER)).json()["data"][0][
            "versions"
        ]
    }
    assert stages == {1: "archived", 2: "production"}
    archived = await env.client.post(f"{base}/2/archive", headers=ANALYST)
    assert archived.json()["data"]["stage"] == "archived"

    assert (await env.client.post(f"{base}/1/promote", headers=VIEWER)).status_code == 403
    assert (await env.client.post(f"{base}/9/promote", headers=ANALYST)).status_code == 404


async def test_predict_uses_production_model_and_batch_returns_202(env: Env) -> None:
    model_id = await register_model(env, count=1)
    body = {"model_id": str(model_id), "rows": [{"a": 1, "b": 2}]}
    no_production = await env.client.post("/api/v1/inference/predict", json=body, headers=VIEWER)
    assert no_production.status_code == 404
    assert no_production.json()["error"]["code"] == "no_production_version"

    await env.client.post(f"/api/v1/models/{model_id}/versions/1/promote", headers=ANALYST)
    predicted = await env.client.post("/api/v1/inference/predict", json=body, headers=VIEWER)
    assert predicted.status_code == 200
    assert predicted.json() == {"data": {"predictions": [2], "model_version": 1}}
    empty = await env.client.post(
        "/api/v1/inference/predict", json={"model_id": str(model_id), "rows": []}, headers=VIEWER
    )
    assert empty.status_code == 422

    version = await make_version(env)
    batch = await env.client.post(
        "/api/v1/inference/batch",
        json={"model_id": str(model_id), "dataset_version_id": str(version.id)},
        headers=ANALYST,
    )
    assert batch.status_code == 202 and "job_id" in batch.json()["data"]
    forbidden = await env.client.post(
        "/api/v1/inference/batch",
        json={"model_id": str(model_id), "dataset_version_id": str(version.id)},
        headers=VIEWER,
    )
    assert forbidden.status_code == 403
