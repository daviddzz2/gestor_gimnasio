from dataclasses import dataclass
from datetime import date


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
        """Indica si el pago cubre la fecha indicada."""
        return self.inicio_periodo <= fecha <= self.fin_periodo