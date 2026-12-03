from datetime import datetime
from typing import Protocol
from uuid import UUID


class ClockPort(Protocol):
    def now(self) -> datetime: ...


class IdGeneratorPort(Protocol):
    def new_id(self) -> UUID: ...
