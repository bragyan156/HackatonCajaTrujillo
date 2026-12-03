from uuid import UUID

from core.modules.job import JobType
from tests.conftest import Env, bearer


async def test_list_and_get_jobs_with_filters(env: Env) -> None:
    job = await env.container.job_service.create_and_enqueue(
        JobType.TRAINING, {"k": 1}, created_by=None
    )
    await env.container.job_service.create_and_enqueue(JobType.CLEANING, {}, created_by=None)

    listed = await env.client.get("/api/v1/jobs?type=training", headers=bearer("viewer"))
    assert listed.status_code == 200
    data = listed.json()["data"]
    assert [j["id"] for j in data] == [str(job.id)]
    assert data[0]["status"] == "queued" and data[0]["logs"] == [] and data[0]["progress"] == 0

    fetched = await env.client.get(f"/api/v1/jobs/{job.id}", headers=bearer("viewer"))
    assert fetched.json()["data"]["payload"] == {"k": 1}

    bad = await env.client.get("/api/v1/jobs?status=weird", headers=bearer("viewer"))
    assert bad.status_code == 422


async def test_unknown_job_is_404(env: Env) -> None:
    response = await env.client.get(f"/api/v1/jobs/{UUID(int=404)}", headers=bearer("viewer"))
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
