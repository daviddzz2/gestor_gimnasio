from contextlib import closing
from dataclasses import replace
from datetime import date
from pathlib import Path

from excepciones import NumeroSocioDuplicado, SocioNoEncontrado
from modelos.cuota import Cuota
from modelos.socio import Socio
from persistencia.base_datos import RUTA_BASE_DATOS, conectar


class RepositorioSociosCuotas:
    """Guarda y recupera datos de socios y cuotas en SQLite."""

    def __init__(self, ruta: Path = RUTA_BASE_DATOS) -> None:
        self._ruta = ruta

    def guardar_socio(self, socio: Socio) -> Socio:
        with closing(conectar(self._ruta)) as conexion, conexion:
            cursor = conexion.execute(
                """
                INSERT INTO socios (numero, nombre, contacto, fecha_alta, activo)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(numero) DO NOTHING
                """,
                (
                    socio.numero,
                    socio.nombre,
                    socio.contacto,
                    socio.fecha_alta.isoformat(),
                    int(socio.activo),
                ),
            )
            if cursor.rowcount == 0:
                raise NumeroSocioDuplicado(socio.numero)
            socio_guardado = replace(socio, id=cursor.lastrowid)

        return socio_guardado

    def listar_socios(self) -> list[Socio]:
        with closing(conectar(self._ruta)) as conexion:
            filas = conexion.execute(
                """
                SELECT s.id, s.numero, s.nombre, s.contacto, s.fecha_alta, s.activo,
                       (SELECT MAX(c.fin_periodo) FROM cuotas c WHERE c.socio_id=s.id)
                           AS fin_suscripcion
                FROM socios s
                ORDER BY s.nombre COLLATE NOCASE, s.numero
                """
            ).fetchall()

        return [
            Socio(
                id=fila["id"],
                numero=fila["numero"],
                nombre=fila["nombre"],
                contacto=fila["contacto"],
                fecha_alta=date.fromisoformat(fila["fecha_alta"]),
                activo=bool(fila["activo"]),
                fin_suscripcion=(
                    date.fromisoformat(fila["fin_suscripcion"])
                    if fila["fin_suscripcion"] else None
                ),
            )
            for fila in filas
        ]

    def actualizar_datos_socio(
        self, socio_id: int, nombre: str, contacto: str
    ) -> None:
        with closing(conectar(self._ruta)) as conexion, conexion:
            cursor = conexion.execute(
                "UPDATE socios SET nombre = ?, contacto = ? WHERE id = ?",
                (nombre, contacto, socio_id),
            )
            if cursor.rowcount == 0:
                raise SocioNoEncontrado(socio_id)

    def dar_de_baja_socio(self, socio_id: int) -> None:
        with closing(conectar(self._ruta)) as conexion, conexion:
            cursor = conexion.execute(
                "UPDATE socios SET activo = 0 WHERE id = ?", (socio_id,)
            )
            if cursor.rowcount == 0:
                raise SocioNoEncontrado(socio_id)

    def guardar_cuota(self, cuota: Cuota) -> Cuota:
        with closing(conectar(self._ruta)) as conexion, conexion:
            cursor = conexion.execute(
                """
                INSERT INTO cuotas (
                    socio_id, importe_centimos, fecha_pago,
                    inicio_periodo, fin_periodo
                )
                SELECT id, ?, ?, ?, ?
                FROM socios
                WHERE id = ?
                """,
                (
                    cuota.importe_centimos,
                    cuota.fecha_pago.isoformat(),
                    cuota.inicio_periodo.isoformat(),
                    cuota.fin_periodo.isoformat(),
                    cuota.socio_id,
                ),
            )
            if cursor.rowcount == 0:
                raise SocioNoEncontrado(cuota.socio_id)
            cuota_guardada = replace(cuota, id=cursor.lastrowid)

        return cuota_guardada

    def listar_cuotas_de_socio(self, socio_id: int) -> list[Cuota]:
        with closing(conectar(self._ruta)) as conexion:
            filas = conexion.execute(
                """
                SELECT id, socio_id, importe_centimos, fecha_pago,
                       inicio_periodo, fin_periodo
                FROM cuotas
                WHERE socio_id = ?
                ORDER BY fecha_pago DESC, id DESC
                """,
                (socio_id,),
            ).fetchall()

        return [
            Cuota(
                id=fila["id"],
                socio_id=fila["socio_id"],
                importe_centimos=fila["importe_centimos"],
                fecha_pago=date.fromisoformat(fila["fecha_pago"]),
                inicio_periodo=date.fromisoformat(fila["inicio_periodo"]),
                fin_periodo=date.fromisoformat(fila["fin_periodo"]),
            )
            for fila in filas
        ]

    def listar_socios_activos_sin_cuota_vigente(
        self, fecha: date
    ) -> list[tuple[str, str, bool, bool]]:
        """Devuelve número, nombre y si hay cuotas pasadas o futuras."""
        with closing(conectar(self._ruta)) as conexion:
            filas = conexion.execute(
                """
                SELECT s.numero, s.nombre,
                       EXISTS (
                           SELECT 1 FROM cuotas AS c
                           WHERE c.socio_id = s.id AND c.fin_periodo < :dia
                       ) AS tiene_cuota_pasada,
                       EXISTS (
                           SELECT 1 FROM cuotas AS c
                           WHERE c.socio_id = s.id AND c.inicio_periodo > :dia
                       ) AS tiene_cuota_futura
                FROM socios AS s
                WHERE s.activo = 1
                  AND NOT EXISTS (
                      SELECT 1 FROM cuotas AS c
                      WHERE c.socio_id = s.id
                        AND :dia BETWEEN c.inicio_periodo AND c.fin_periodo
                  )
                ORDER BY s.nombre COLLATE NOCASE, s.numero
                """,
                {"dia": fecha.isoformat()},
            ).fetchall()

        return [
            (
                fila["numero"],
                fila["nombre"],
                bool(fila["tiene_cuota_pasada"]),
                bool(fila["tiene_cuota_futura"]),
            )
            for fila in filas
        ]
