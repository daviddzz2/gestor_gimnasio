from contextlib import closing
from dataclasses import replace
from datetime import date
from pathlib import Path

from excepciones import NumeroSocioDuplicado
from modelos.socio import Socio
from persistencia.base_datos import RUTA_BASE_DATOS, conectar


class RepositorioSociosCuotas:
    """Guarda y recupera datos de socios y cuotas en SQLite."""

    def __init__(self, ruta: Path = RUTA_BASE_DATOS) -> None:
        self._ruta = ruta

    def guardar_socio(self, socio: Socio) -> Socio:
        """Inserta un socio nuevo y devuelve su ficha con el ID asignado."""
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
        """Devuelve las fichas, incluidas las bajas, ordenadas por nombre."""
        with closing(conectar(self._ruta)) as conexion:
            filas = conexion.execute(
                """
                SELECT id, numero, nombre, contacto, fecha_alta, activo
                FROM socios
                ORDER BY nombre COLLATE NOCASE, numero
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
            )
            for fila in filas
        ]