"""Source module: registered data sources and credentials at rest.

Public API only; ORM models are never exported.
"""

from core.modules.source.application.ports import (
    SecretCipherPort,
    SourceConnectorPort,
    SourceRepositoryPort,
)
from core.modules.source.application.services import (
    SourceService,
)
from core.modules.source.domain.entities import (
    Source,
    SourceType,
)
from core.modules.source.domain.errors import (
    ConnectorNotImplementedError,
    DuplicateSourceError,
    SourceNotFoundError,
)
from core.modules.source.infrastructure.adapters import (
    FernetSecretCipher,
    FileCsvConnector,
    SampleDataConnector,
)
from core.modules.source.infrastructure.persistence.sqlalchemy import (
    SqlAlchemySourceRepository,
)

__all__ = [
    "ConnectorNotImplementedError",
    "DuplicateSourceError",
    "FernetSecretCipher",
    "FileCsvConnector",
    "SampleDataConnector",
    "SecretCipherPort",
    "Source",
    "SourceConnectorPort",
    "SourceNotFoundError",
    "SourceRepositoryPort",
    "SourceService",
    "SourceType",
    "SqlAlchemySourceRepository",
]
