"""Application service for CAUCE: portfolio, alerts, interventions, and SBS simulation."""

from core.modules.cauce.application.ports import CauceRepositoryPort
from core.modules.cauce.domain.entities import (
    AgenciaItem,
    AlertaItem,
    AsesorItem,
    ClienteCarteraItem,
    ClienteDetalle,
    CreateIntervencionInput,
    DistritoRiesgo,
    IntervencionItem,
    ResumenCartera,
    SimulacionClienteImpacto,
    SimulacionResultado,
    UpdateIntervencionInput,
)
from core.shared.domain.errors import NotFoundError, ValidationError

_SBS_FIXED_RATES: dict[tuple[str, str], float] = {
    ("cpp", "sin_garantia"): 0.05,
    ("cpp", "preferida"): 0.025,
    ("cpp", "muy_rapida_realizacion"): 0.0125,
    ("cpp", "autoliquidable"): 0.01,
    ("deficiente", "sin_garantia"): 0.25,
    ("deficiente", "preferida"): 0.125,
    ("deficiente", "muy_rapida_realizacion"): 0.0625,
    ("deficiente", "autoliquidable"): 0.01,
    ("dudoso", "sin_garantia"): 0.60,
    ("dudoso", "preferida"): 0.30,
    ("dudoso", "muy_rapida_realizacion"): 0.15,
    ("dudoso", "autoliquidable"): 0.01,
    ("perdida", "sin_garantia"): 1.00,
    ("perdida", "preferida"): 0.60,
    ("perdida", "muy_rapida_realizacion"): 0.30,
    ("perdida", "autoliquidable"): 0.01,
}


def calificacion_sbs_por_atraso(tipo_credito_sbs: str, dias: int) -> str:
    """SBS Res. 11356-2008 debtor classification by days past due."""
    if tipo_credito_sbs == "hipotecario":
        if dias <= 30:
            return "normal"
        if dias <= 60:
            return "cpp"
        if dias <= 120:
            return "deficiente"
        if dias <= 365:
            return "dudoso"
        return "perdida"
    if tipo_credito_sbs in ("corporativo", "gran_empresa", "mediana_empresa"):
        if dias <= 15:
            return "normal"
        if dias <= 60:
            return "cpp"
        if dias <= 120:
            return "deficiente"
        if dias <= 365:
            return "dudoso"
        return "perdida"
    if dias <= 8:
        return "normal"
    if dias <= 30:
        return "cpp"
    if dias <= 60:
        return "deficiente"
    if dias <= 120:
        return "dudoso"
    return "perdida"


def calcular_provision_sbs(
    tipo_credito_sbs: str,
    calificacion: str,
    tipo_garantia: str,
    saldo_capital: float,
    valor_garantia: float,
) -> float:
    """Deterministic SBS fixed-rate provisioning (no procyclical component)."""
    if calificacion == "normal":
        rate = 0.007 if tipo_credito_sbs in ("hipotecario", "corporativo", "gran_empresa") else 0.01
        return round(saldo_capital * rate, 2)

    effective_garantia = tipo_garantia
    # SBS rule: Tabla 2/3 restrictions for general consumer loans
    if tipo_credito_sbs in ("consumo_revolvente", "consumo_no_revolvente") and tipo_garantia in (
        "preferida",
        "muy_rapida_realizacion",
    ):
        effective_garantia = "sin_garantia"

    covered = min(max(valor_garantia, 0.0), saldo_capital)
    uncovered = max(saldo_capital - covered, 0.0)
    rate_cov = _SBS_FIXED_RATES.get((calificacion, effective_garantia), 1.0)
    rate_uncov = _SBS_FIXED_RATES.get((calificacion, "sin_garantia"), 1.0)
    return round(covered * rate_cov + uncovered * rate_uncov, 2)


class CauceService:
    """Orchestrates CAUCE portfolio queries, alerts, interventions, and SBS scenario simulation."""

    def __init__(self, repo: CauceRepositoryPort) -> None:
        self._repo = repo

    async def get_resumen(self) -> ResumenCartera:
        cartera = await self._repo.list_cartera()
        alertas = await self._repo.list_alertas(only_unread=True)
        intervenciones = await self._repo.list_intervenciones()
        conteo = {"verde": 0, "amarillo": 0, "naranja": 0, "rojo": 0}
        saldo_total = 0.0
        saldo_critico = 0.0
        provision_total = 0.0
        perdida_total = 0.0
        for item in cartera:
            saldo_total += item.saldo_capital
            provision_total += item.provision_actual
            perdida_total += item.perdida_esperada
            if item.nivel_riesgo in conteo:
                conteo[item.nivel_riesgo] += 1
            if item.nivel_riesgo in ("rojo", "naranja"):
                saldo_critico += item.saldo_capital
        pendientes_int = sum(1 for i in intervenciones if i.resultado == "pendiente")
        return ResumenCartera(
            total_clientes=len({c.cliente_id for c in cartera}),
            total_creditos=len(cartera),
            saldo_total=round(saldo_total, 2),
            saldo_expuesto_critico=round(saldo_critico, 2),
            provision_actual_total=round(provision_total, 2),
            perdida_esperada_total=round(perdida_total, 2),
            conteo_por_nivel=conteo,
            alertas_pendientes=len(alertas),
            intervenciones_pendientes=pendientes_int,
        )

    async def list_cartera(
        self,
        *,
        nivel_riesgo: str | None = None,
        ubigeo: str | None = None,
        asesor_id: str | None = None,
        agencia_id: str | None = None,
        search: str | None = None,
    ) -> list[ClienteCarteraItem]:
        return await self._repo.list_cartera(
            nivel_riesgo=nivel_riesgo,
            ubigeo=ubigeo,
            asesor_id=asesor_id,
            agencia_id=agencia_id,
            search=search,
        )

    async def get_cliente(self, cliente_id: str) -> ClienteDetalle:
        detalle = await self._repo.get_cliente_detalle(cliente_id)
        if detalle is None:
            raise NotFoundError(f"Cliente '{cliente_id}' no encontrado")
        return detalle

    async def list_distritos(self) -> list[DistritoRiesgo]:
        return await self._repo.list_distritos()

    async def list_alertas(self, *, only_unread: bool = False) -> list[AlertaItem]:
        return await self._repo.list_alertas(only_unread=only_unread)

    async def mark_alerta_leida(self, alerta_id: str) -> AlertaItem:
        item = await self._repo.mark_alerta_leida(alerta_id)
        if item is None:
            raise NotFoundError(f"Alerta '{alerta_id}' no encontrada")
        return item

    async def list_intervenciones(self, *, cliente_id: str | None = None) -> list[IntervencionItem]:
        return await self._repo.list_intervenciones(cliente_id=cliente_id)

    async def create_intervencion(self, payload: CreateIntervencionInput) -> IntervencionItem:
        if payload.nivel_verificacion not in (1, 2, 3):
            raise ValidationError("nivel_verificacion debe ser 1, 2 o 3")
        return await self._repo.create_intervencion(payload)

    async def update_intervencion(
        self, intervencion_id: str, payload: UpdateIntervencionInput
    ) -> IntervencionItem:
        updated = await self._repo.update_intervencion(intervencion_id, payload)
        if updated is None:
            raise NotFoundError(f"Intervención '{intervencion_id}' no encontrada")
        return updated

    async def list_agencias(self) -> list[AgenciaItem]:
        return await self._repo.list_agencias()

    async def list_asesores(self) -> list[AsesorItem]:
        return await self._repo.list_asesores()

    async def simular_escenario(
        self, *, horizonte_meses: int = 6, severidad: str = "fuerte"
    ) -> SimulacionResultado:
        if horizonte_meses not in (1, 3, 6, 9, 12):
            raise ValidationError("horizonte_meses debe estar entre 1, 3, 6, 9 o 12")
        sev_mult = {"normal": 0.25, "moderado": 0.60, "fuerte": 1.0}.get(severidad)
        if sev_mult is None:
            raise ValidationError("severidad debe ser normal, moderado o fuerte")

        cartera = await self._repo.list_cartera()
        impactos: list[SimulacionClienteImpacto] = []
        prov_act_tot = 0.0
        prov_req_tot = 0.0
        gasto_tot = 0.0
        mora_30_tot = 0.0
        criticos = 0

        for c in cartera:
            # Factor f combines climate probability, sector sensitivity, and severity
            climate_factor = max(
                c.prob_emergencia_climatica, 0.2 if c.nivel_riesgo == "rojo" else 0.0
            )
            sens_factor = min(max(c.dependencia_climatica_max, 1), 5) / 5.0
            f = min(1.0, climate_factor * sens_factor * sev_mult)
            if c.nivel_riesgo == "verde" and severidad == "normal":
                f = 0.0

            dias_proj = max(0, round(c.dias_atraso + 30 * horizonte_meses * f))
            calif_proj = calificacion_sbs_por_atraso(c.tipo_credito_sbs, dias_proj)
            prov_req = calcular_provision_sbs(
                c.tipo_credito_sbs,
                calif_proj,
                c.tipo_garantia_sbs,
                c.saldo_capital,
                c.valor_garantia,
            )
            prov_act = calcular_provision_sbs(
                c.tipo_credito_sbs,
                c.calificacion_sbs,
                c.tipo_garantia_sbs,
                c.saldo_capital,
                c.valor_garantia,
            )
            gasto = round(max(0.0, prov_req - prov_act), 2)
            nueva_mora = c.saldo_capital if (c.dias_atraso <= 30 and dias_proj > 30) else 0.0

            prov_act_tot += prov_act
            prov_req_tot += prov_req
            gasto_tot += gasto
            mora_30_tot += nueva_mora
            if calif_proj in ("dudoso", "perdida") or c.nivel_riesgo == "rojo":
                criticos += 1

            impactos.append(
                SimulacionClienteImpacto(
                    cliente_id=c.cliente_id,
                    codigo_cliente=c.codigo_cliente,
                    nombre=c.nombre,
                    tipo_credito_sbs=c.tipo_credito_sbs,
                    distrito=c.distrito,
                    saldo_capital=c.saldo_capital,
                    dias_atraso_actual=c.dias_atraso,
                    dias_atraso_proyectado=dias_proj,
                    calificacion_actual=c.calificacion_sbs,
                    calificacion_proyectada=calif_proj,
                    provision_actual=prov_act,
                    provision_requerida=prov_req,
                    gasto_provisiones=gasto,
                    nueva_mora_30d=nueva_mora,
                )
            )

        impactos.sort(key=lambda x: x.gasto_provisiones, reverse=True)
        return SimulacionResultado(
            horizonte_meses=horizonte_meses,
            severidad=severidad,
            total_clientes_evaluados=len(impactos),
            clientes_criticos=criticos,
            provision_actual_total=round(prov_act_tot, 2),
            provision_requerida_total=round(prov_req_tot, 2),
            gasto_provisiones_total=round(gasto_tot, 2),
            nueva_mora_30d_total=round(mora_30_tot, 2),
            top_pareto=impactos,
        )
