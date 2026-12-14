from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from sqlite3 import Row
from zoneinfo import ZoneInfo

from excepciones import SocioNoEncontrado
from persistencia.repositorio_asistencia import RepositorioAsistencia


ZONA_GIMNASIO = ZoneInfo("Europe/Madrid")
DIAS_AVISO_VENCIMIENTO = 7


class SocioInactivo(ValueError):
    """El estado del socio impide registrar su entrada."""


class ConfirmacionCuotaRequerida(ValueError):
    """Recepción debe confirmar la entrada del socio sin cobertura vigente."""


@dataclass(frozen=True)
class FichaRecepcion:
    id: int
    numero: str
    nombre: str
    activo: bool
    situacion_cuota: str
    vigente_hasta: date | None


@dataclass(frozen=True)
class IndicadoresRecepcion:
    socios_activos: int
    entradas_hoy: int
    cuotas_proximas: int


class ServicioRecepcion:
    """Aplica las reglas de entrada y calcula los indicadores de recepción."""

    def __init__(self, repositorio: RepositorioAsistencia) -> None:
        self._repositorio = repositorio

    def buscar_socios(self, texto: str = "") -> list[FichaRecepcion]:
        hoy = datetime.now(ZONA_GIMNASIO).date()
        termino = texto.strip().casefold()

        return [
            ficha
            for ficha in self._listar_fichas(hoy)
            if termino in ficha.nombre.casefold() or termino in ficha.numero.casefold()
        ]

    def obtener_ficha(self, socio_id: int) -> FichaRecepcion:
        hoy = datetime.now(ZONA_GIMNASIO).date()
        with self._repositorio.transaccion() as conexion:
            filas = self._repositorio.obtener_socio_con_cobertura(
                socio_id, conexion
            )
        if not filas:
            raise SocioNoEncontrado(socio_id)
        return self._crear_ficha(filas, hoy)

    def indicadores(self) -> IndicadoresRecepcion:
        hoy = datetime.now(ZONA_GIMNASIO).date()
        inicio = datetime.combine(hoy, time.min, tzinfo=ZONA_GIMNASIO)
        fin = datetime.combine(
            hoy + timedelta(days=1), time.min, tzinfo=ZONA_GIMNASIO
        )
        limite = hoy + timedelta(days=DIAS_AVISO_VENCIMIENTO)
        activos = [ficha for ficha in self._listar_fichas(hoy) if ficha.activo]

        cuotas_proximas = sum(
            ficha.vigente_hasta is not None and ficha.vigente_hasta <= limite
            for ficha in activos
        )

        return IndicadoresRecepcion(
            socios_activos=len(activos),
            entradas_hoy=self._repositorio.contar_entradas(inicio, fin),
            cuotas_proximas=cuotas_proximas,
        )

    def registrar_entrada(
        self,
        socio_id: int,
        solicitud_id: str,
        *,
        confirmar_sin_cuota: bool = False,
    ) -> bool:
        """Devuelve True si se guarda una entrada nueva."""
        with self._repositorio.transaccion() as conexion:
            if self._repositorio.entrada_existe(solicitud_id, conexion):
                return False

            ahora = datetime.now(ZONA_GIMNASIO)
            filas = self._repositorio.obtener_socio_con_cobertura(
                socio_id, conexion
            )
            if not filas:
                raise SocioNoEncontrado(socio_id)

            ficha = self._crear_ficha(filas, ahora.date())

            if not ficha.activo:
                raise SocioInactivo(
                    "El socio está de baja. Su estado impide registrar la entrada."
                )

            sin_cuota_vigente = ficha.vigente_hasta is None
            if sin_cuota_vigente and not confirmar_sin_cuota:
                raise ConfirmacionCuotaRequerida(ficha.situacion_cuota)

            self._repositorio.guardar_entrada(
                socio_id=socio_id,
                fecha_hora=ahora,
                solicitud_id=solicitud_id,
                cuota_confirmada=sin_cuota_vigente and confirmar_sin_cuota,
                conexion=conexion,
            )

        return True

    def _listar_fichas(self, hoy: date) -> list[FichaRecepcion]:
        filas_por_socio: dict[int, list[Row]] = {}
        for fila in self._repositorio.listar_socios_con_cobertura():
            filas_por_socio.setdefault(fila["id"], []).append(fila)

        return [
            self._crear_ficha(filas, hoy)
            for filas in filas_por_socio.values()
        ]

    @staticmethod
    def _crear_ficha(filas: list[Row], hoy: date) -> FichaRecepcion:
        socio = filas[0]
        periodos = [
            (
                date.fromisoformat(fila["inicio_periodo"]),
                date.fromisoformat(fila["fin_periodo"]),
            )
            for fila in filas
            if fila["inicio_periodo"] is not None
        ]

        vigente_hasta = max(
            (fin for inicio, fin in periodos if inicio <= hoy <= fin),
            default=None,
        )

        if vigente_hasta is not None:
            for inicio, fin in periodos:
                if inicio.toordinal() > vigente_hasta.toordinal() + 1:
                    break
                vigente_hasta = max(vigente_hasta, fin)
            situacion = "Cuota vigente"
        elif any(fin < hoy for _, fin in periodos):
            situacion = "Cuota vencida"
        elif periodos:
            situacion = "Cuota aún no iniciada"
        else:
            situacion = "Sin cuota registrada"

        return FichaRecepcion(
            id=socio["id"],
            numero=socio["numero"],
            nombre=socio["nombre"],
            activo=bool(socio["activo"]),
            situacion_cuota=situacion,
            vigente_hasta=vigente_hasta,
        )