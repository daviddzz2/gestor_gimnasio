import re
import unicodedata
from datetime import date, timedelta
from decimal import Decimal

from excepciones import DatosCuotaInvalidos, DatosSocioInvalidos
from modelos.cuota import DIAS_VENCIMIENTO, Cuota, calcular_cobertura_cuota
from modelos.socio import Socio
from persistencia.repositorio_socios_cuotas import RepositorioSociosCuotas


_ORDEN_ALFABETICO = {
    letra: indice
    for indice, letra in enumerate("abcdefghijklmnñopqrstuvwxyz")
}


def _clave_alfabetica(texto: str) -> tuple[int, ...]:
    caracteres = []
    for caracter in unicodedata.normalize("NFD", texto.casefold()):
        if unicodedata.combining(caracter):
            if caracter == "\u0303" and caracteres and caracteres[-1] == "n":
                caracteres[-1] = "ñ"
            continue
        caracteres.append(caracter)
    return tuple(
        _ORDEN_ALFABETICO.get(caracter, 100 + ord(caracter))
        for caracter in caracteres
    )


class ServicioSociosCuotas:
    """Aplica las reglas de gestión de socios y cuotas."""

    def __init__(self, repositorio: RepositorioSociosCuotas) -> None:
        self._repositorio = repositorio

    def dar_de_alta(self, numero: str, nombre: str, contacto: str) -> Socio:
        numero = numero.strip()
        if not numero:
            raise DatosSocioInvalidos("Introduce el número de socio.")

        nombre, contacto = self._validar_nombre_y_contacto(nombre, contacto)
        socio = Socio(
            numero=numero, nombre=nombre, contacto=contacto, fecha_alta=date.today()
        )
        return self._repositorio.guardar_socio(socio)

    def listar_socios(self) -> list[Socio]:
        return sorted(
            self._repositorio.listar_socios(),
            key=lambda socio: (
                _clave_alfabetica(socio.nombre),
                socio.numero.casefold(),
            ),
        )

    def editar_socio(self, socio_id: int, nombre: str, contacto: str) -> None:
        nombre, contacto = self._validar_nombre_y_contacto(nombre, contacto)
        self._repositorio.actualizar_datos_socio(socio_id, nombre, contacto)

    def dar_de_baja(self, socio_id: int) -> None:
        self._repositorio.dar_de_baja_socio(socio_id)

    @staticmethod
    def _validar_nombre_y_contacto(nombre: str, contacto: str) -> tuple[str, str]:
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
        return self._repositorio.listar_cuotas_de_socio(socio_id)

    def listar_avisos_cuotas(
        self, fecha: date | None = None
    ) -> list[dict[str, str]]:
        dia = fecha if fecha is not None else date.today()
        avisos = []
        limite = dia + timedelta(days=DIAS_VENCIMIENTO)
        for socio in self._repositorio.listar_socios():
            if not socio.activo or socio.id is None:
                continue
            cuotas = self._repositorio.listar_cuotas_de_socio(socio.id)
            periodos = [
                (cuota.inicio_periodo, cuota.fin_periodo) for cuota in cuotas
            ]
            estado, fin = calcular_cobertura_cuota(periodos, dia)
            if fin is None:
                motivo = estado
            elif fin <= limite:
                motivo = f"Cuota próxima a vencer · {fin:%d/%m/%Y}"
            else:
                continue
            avisos.append({
                "numero": socio.numero,
                "nombre": socio.nombre,
                "motivo": motivo,
            })

        return avisos
