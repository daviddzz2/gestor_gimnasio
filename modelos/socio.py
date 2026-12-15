from dataclasses import dataclass
from datetime import date


@dataclass
class Socio:
    """Representa la ficha de un socio del gimnasio."""

    numero: str
    nombre: str
    contacto: str
    fecha_alta: date
    activo: bool = True
    id: int | None = None
    fin_suscripcion: date | None = None

    def dar_de_baja(self) -> None:
        """Marca al socio como inactivo para conservar su historial."""
        self.activo = False