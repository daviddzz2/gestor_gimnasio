import re
from datetime import date
from decimal import Decimal

from excepciones import DatosCuotaInvalidos, DatosSocioInvalidos
from modelos.cuota import Cuota
from modelos.socio import Socio
from persistencia.repositorio_socios_cuotas import RepositorioSociosCuotas


class ServicioSociosCuotas:
    """Aplica las reglas de gestión de socios y cuotas."""

    def __init__(self, repositorio: RepositorioSociosCuotas) -> None:
        self._repositorio = repositorio

    def dar_de_alta(self, numero: str, nombre: str, contacto: str) -> Socio:
        """Valida los datos y devuelve el socio guardado."""
        numero = numero.strip()
        nombre = nombre.strip()
        contacto = contacto.strip()

        if not numero:
            raise DatosSocioInvalidos("Introduce el número de socio.")
        if not nombre:
            raise DatosSocioInvalidos("Introduce el nombre del socio.")
        if not contacto:
            raise DatosSocioInvalidos("Introduce un dato de contacto.")

        socio = Socio(
            numero=numero,
            nombre=nombre,
            contacto=contacto,
            fecha_alta=date.today(),
        )

        return self._repositorio.guardar_socio(socio)

    def listar_socios(self) -> list[Socio]:
        """Devuelve los socios registrados para mostrarlos en la interfaz."""
        return self._repositorio.listar_socios()

    def registrar_pago(
        self,
        *,
        socio_id: int,
        importe: str,
        fecha_pago: date,
        inicio_periodo: date,
        fin_periodo: date,
    ) -> Cuota:
        """Valida un pago y devuelve la cuota guardada."""
        importe = importe.strip()

        if re.fullmatch(r"[0-9]{1,17}(?:[.,][0-9]{1,2})?", importe) is None:
            raise DatosCuotaInvalidos(
                "Introduce el importe en euros con hasta dos decimales, "
                "por ejemplo 29,90."
            )

        importe_centimos = int(Decimal(importe.replace(",", ".")) * 100)

        if not 0 < importe_centimos <= 2**63 - 1:
            raise DatosCuotaInvalidos(
                "El importe debe ser positivo y estar dentro del rango admitido."
            )

        if fin_periodo < inicio_periodo:
            raise DatosCuotaInvalidos(
                "El fin del periodo debe ser igual o posterior al inicio."
            )

        cuota = Cuota(
            socio_id=socio_id,
            importe_centimos=importe_centimos,
            fecha_pago=fecha_pago,
            inicio_periodo=inicio_periodo,
            fin_periodo=fin_periodo,
        )
        return self._repositorio.guardar_cuota(cuota)

    def listar_cuotas_de_socio(self, socio_id: int) -> list[Cuota]:
        """Devuelve el historial de pagos del socio."""
        return self._repositorio.listar_cuotas_de_socio(socio_id)