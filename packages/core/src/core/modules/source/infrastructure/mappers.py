from core.modules.source.domain.entities import Source, SourceType
from core.modules.source.infrastructure.persistence.sqlalchemy.models import SourceModel


def to_domain(m: SourceModel) -> Source:
    return Source(
        id=m.id,
        name=m.name,
        type=SourceType(m.type),
        config=m.config,
        credentials_encrypted=m.credentials_encrypted,
        created_by=m.created_by,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


def write(m: SourceModel, s: Source) -> None:
    m.id = s.id
    m.name = s.name
    m.type = s.type.value
    m.config = dict(s.config)
    m.credentials_encrypted = s.credentials_encrypted
    m.created_by = s.created_by
    m.created_at = s.created_at
    m.updated_at = s.updated_at
