from dataclasses import dataclass
from datetime import date, timedelta


DIAS_VENCIMIENTO = 7


def calcular_cobertura_cuota(
    periodos: list[tuple[date, date]], dia: date
) -> tuple[str, date | None]:
    periodos = sorted(periodos)
    fin = max((fin for inicio, fin in periodos if inicio <= dia <= fin), default=None)
    if fin is None:
        if any(fin < dia for _, fin in periodos):
            return "Cuota vencida", None
        return ("Cuota aún no iniciada" if periodos else "Sin cuota registrada"), None

    for inicio, fin_periodo in periodos:
        if inicio > fin + timedelta(days=1):
            break
        fin = max(fin, fin_periodo)
    return "Cuota vigente", fin


@dataclass
class Cuota:
    """Representa un pago y el periodo de acceso que cubre."""

    socio_id: int
    importe_centimos: int
    fecha_pago: date
    inicio_periodo: date
    fin_periodo: date
    id: int | None = None

    def cubre_fecha(self, fecha: date) -> bool:
        return self.inicio_periodo <= fecha <= self.fin_periodo
