"""The on-disk format of a trained model: a joblib-serialized ``ModelBundle``.

Shared by the sklearn trainer (writes) and the joblib predictor (reads) so both agree.
"""

import io
from dataclasses import dataclass
from typing import Any

import joblib


@dataclass(frozen=True, slots=True)
class ModelBundle:
    estimator: Any
    feature_columns: tuple[str, ...]
    target_column: str
    algorithm: str
    task: str  # "classification" | "regression"


def dump_bundle(bundle: ModelBundle) -> bytes:
    buffer = io.BytesIO()
    joblib.dump(bundle, buffer)
    return buffer.getvalue()


def load_bundle(data: bytes) -> ModelBundle:
    bundle = joblib.load(io.BytesIO(data))
    if not isinstance(bundle, ModelBundle):
        raise ValueError("Artifact is not a ModelBundle")
    return bundle
