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
        if not numero:
            raise DatosSocioInvalidos("Introduce el número de socio.")

        nombre, contacto = self._validar_nombre_y_contacto(nombre, contacto)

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

    def editar_socio(self, socio_id: int, nombre: str, contacto: str) -> None:
        """Valida y guarda los cambios en la ficha de un socio."""
        nombre, contacto = self._validar_nombre_y_contacto(nombre, contacto)
        self._repositorio.actualizar_datos_socio(socio_id, nombre, contacto)

    def dar_de_baja(self, socio_id: int) -> None:
        """Da de baja a un socio conservando su historial."""
        self._repositorio.dar_de_baja_socio(socio_id)

    @staticmethod
    def _validar_nombre_y_contacto(
        nombre: str, contacto: str
    ) -> tuple[str, str]:
        nombre = nombre.strip()
        contacto = contacto.strip()

        if not nombre:
            raise DatosSocioInvalidos("Introduce el nombre del socio.")
        if not contacto:
            raise DatosSocioInvalidos("Introduce un dato de contacto.")

        return nombre, contacto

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

    def listar_avisos_cuotas(
        self, fecha: date | None = None
    ) -> list[dict[str, str]]:
        """Devuelve los avisos de cuotas para la fecha indicada."""
        dia = fecha if fecha is not None else date.today()
        socios = self._repositorio.listar_socios_activos_sin_cuota_vigente(dia)

        avisos = []
        for numero, nombre, tiene_cuota_pasada, tiene_cuota_futura in socios:
            if tiene_cuota_pasada:
                motivo = "Cuota vencida"
            elif tiene_cuota_futura:
                motivo = "Cuota aún no iniciada"
            else:
                motivo = "Sin cuota registrada"

            avisos.append({"numero": numero, "nombre": nombre, "motivo": motivo})

        return avisos