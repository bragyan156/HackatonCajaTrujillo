"""Ports for the CAUCE module."""

from typing import Protocol

from core.modules.cauce.domain.entities import (
    AgenciaItem,
    AlertaItem,
    AsesorItem,
    ClienteCarteraItem,
    ClienteDetalle,
    CreateIntervencionInput,
    DistritoRiesgo,
    IntervencionItem,
    UpdateIntervencionInput,
)


class CauceRepositoryPort(Protocol):
    async def list_cartera(
        self,
        *,
        nivel_riesgo: str | None = None,
        ubigeo: str | None = None,
        asesor_id: str | None = None,
        agencia_id: str | None = None,
        search: str | None = None,
    ) -> list[ClienteCarteraItem]: ...

    async def get_cliente_detalle(self, cliente_id: str) -> ClienteDetalle | None: ...

    async def list_distritos(self) -> list[DistritoRiesgo]: ...

    async def list_alertas(self, *, only_unread: bool = False) -> list[AlertaItem]: ...

    async def mark_alerta_leida(self, alerta_id: str) -> AlertaItem | None: ...

    async def list_intervenciones(
        self, *, cliente_id: str | None = None
    ) -> list[IntervencionItem]: ...

    async def create_intervencion(self, payload: CreateIntervencionInput) -> IntervencionItem: ...

    async def update_intervencion(
        self, intervencion_id: str, payload: UpdateIntervencionInput
    ) -> IntervencionItem | None: ...

    async def list_agencias(self) -> list[AgenciaItem]: ...

    async def list_asesores(self) -> list[AsesorItem]: ...
