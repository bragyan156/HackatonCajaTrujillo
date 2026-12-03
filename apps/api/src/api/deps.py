"""FastAPI dependencies. Everything is read from ``request.app.state.container``."""

from fastapi import Depends, Request

from core.container import Container
from core.modules.auth import Principal
from core.modules.dataset import DatasetService, DatasetVersionService
from core.modules.job import JobService
from core.shared.domain.errors import UnauthorizedError


def get_container(request: Request) -> Container:
    container: Container = request.app.state.container
    return container


def get_principal(request: Request) -> Principal:
    principal: Principal | None = getattr(request.state, "principal", None)
    if principal is None:
        raise UnauthorizedError("Authentication required")
    return principal


def get_dataset_service(container: Container = Depends(get_container)) -> DatasetService:
    return container.dataset_service


def get_dataset_version_service(
    container: Container = Depends(get_container),
) -> DatasetVersionService:
    return container.dataset_version_service


def get_job_service(container: Container = Depends(get_container)) -> JobService:
    return container.job_service
