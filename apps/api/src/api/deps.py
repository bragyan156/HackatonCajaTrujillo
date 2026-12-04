"""FastAPI dependencies. Everything is read from ``request.app.state.container``."""

from fastapi import Depends, Request

from core.container import Container
from core.modules.auth import Principal
from core.modules.cauce import CauceService
from core.modules.cleaning import CleaningService
from core.modules.dataset import DatasetService, DatasetVersionService
from core.modules.evidence import EvidenceService
from core.modules.extraction import ExtractionService
from core.modules.inference import InferenceService
from core.modules.job import JobService
from core.modules.model_registry import ModelRegistryService
from core.modules.source import SourceService
from core.modules.training import TrainingService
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


def get_source_service(container: Container = Depends(get_container)) -> SourceService:
    return container.source_service


def get_extraction_service(container: Container = Depends(get_container)) -> ExtractionService:
    return container.extraction_service


def get_cleaning_service(container: Container = Depends(get_container)) -> CleaningService:
    return container.cleaning_service


def get_training_service(container: Container = Depends(get_container)) -> TrainingService:
    return container.training_service


def get_model_registry_service(
    container: Container = Depends(get_container),
) -> ModelRegistryService:
    return container.model_registry_service


def get_inference_service(container: Container = Depends(get_container)) -> InferenceService:
    return container.inference_service


def get_evidence_service(container: Container = Depends(get_container)) -> EvidenceService:
    return container.evidence_service


def get_cauce_service(container: Container = Depends(get_container)) -> CauceService:
    return container.cauce_service
