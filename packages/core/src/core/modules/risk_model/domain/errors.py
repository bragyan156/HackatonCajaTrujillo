class RiskModelError(Exception):
    """Base error of the risk_model module."""


class InvalidMetricInputError(RiskModelError, ValueError):
    """The labels or scores given to a metric are malformed."""


class NoCandidatesError(RiskModelError):
    """Model selection was asked to choose among zero results."""

    def __init__(self) -> None:
        super().__init__("no hay modelos para comparar")


class DatasetNotFoundError(RiskModelError, FileNotFoundError):
    def __init__(self, path: str) -> None:
        super().__init__(f"no se encontró el dataset: {path}")
        self.path = path


class InvalidExperimentDataError(RiskModelError, ValueError):
    """The dataset lacks a column, a partition or has missing values."""
