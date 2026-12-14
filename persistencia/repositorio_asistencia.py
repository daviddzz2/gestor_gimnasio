from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from sqlite3 import Connection
from typing import Iterator

from persistencia.base_datos import RUTA_BASE_DATOS, conectar


class RepositorioAsistencia:
    """Persiste las entradas generales en la base de datos del gimnasio."""

    def __init__(self, ruta: Path = RUTA_BASE_DATOS) -> None:
        self._ruta = ruta

    def inicializar(self) -> None:
        with closing(conectar(self._ruta)) as conexion, conexion:
            conexion.executescript(
                """
                CREATE TABLE IF NOT EXISTS entradas_gimnasio (
                    id INTEGER PRIMARY KEY,
                    socio_id INTEGER NOT NULL REFERENCES socios(id),
                    fecha_hora TEXT NOT NULL,
                    solicitud_id TEXT NOT NULL UNIQUE,
                    cuota_confirmada INTEGER NOT NULL
                        CHECK (cuota_confirmada IN (0, 1))
                );

                CREATE INDEX IF NOT EXISTS idx_entradas_fecha
                    ON entradas_gimnasio (fecha_hora);

                CREATE INDEX IF NOT EXISTS idx_entradas_socio_fecha
                    ON entradas_gimnasio (socio_id, fecha_hora);
                """
            )

    @contextmanager
    def transaccion(self) -> Iterator[Connection]:
        """Abre una transacción de escritura y cierra la conexión al terminar."""
        with closing(conectar(self._ruta)) as conexion, conexion:
            conexion.execute("BEGIN IMMEDIATE")
            yield conexion

    def contar_entradas(self, desde: datetime, hasta: datetime) -> int:
        with closing(conectar(self._ruta)) as conexion:
            fila = conexion.execute(
                """
                SELECT COUNT(*) AS total
                FROM entradas_gimnasio
                WHERE fecha_hora >= ? AND fecha_hora < ?
                """,
                (desde.isoformat(), hasta.isoformat()),
            ).fetchone()

        return fila["total"]

    def listar_socios_con_cobertura(
        self, conexion: Connection | None = None
    ) -> list:
        """Obtiene los socios y sus periodos de cuota en una sola consulta."""
        if conexion is None:
            with closing(conectar(self._ruta)) as lectura:
                return self.listar_socios_con_cobertura(lectura)

        return conexion.execute(
            """
            SELECT s.id, s.numero, s.nombre, s.activo,
                   c.inicio_periodo, c.fin_periodo
            FROM socios AS s
            LEFT JOIN cuotas AS c ON c.socio_id = s.id
            ORDER BY s.nombre COLLATE NOCASE, s.id,
                     c.inicio_periodo, c.fin_periodo
            """
        ).fetchall()

    def obtener_socio_con_cobertura(self, socio_id: int, conexion: Connection) -> list:
        return conexion.execute(
            """
            SELECT s.id, s.numero, s.nombre, s.activo,
                   c.inicio_periodo, c.fin_periodo
            FROM socios AS s
            LEFT JOIN cuotas AS c ON c.socio_id = s.id
            WHERE s.id = ?
            ORDER BY c.inicio_periodo, c.fin_periodo
            """,
            (socio_id,),
        ).fetchall()

    def entrada_existe(
        self, solicitud_id: str, conexion: Connection
    ) -> bool:
        fila = conexion.execute(
            "SELECT 1 FROM entradas_gimnasio WHERE solicitud_id = ?",
            (solicitud_id,),
        ).fetchone()
        return fila is not None

    def guardar_entrada(
        self,
        *,
        socio_id: int,
        fecha_hora: datetime,
        solicitud_id: str,
        cuota_confirmada: bool,
        conexion: Connection,
    ) -> None:
        conexion.execute(
            """
            INSERT INTO entradas_gimnasio (
                socio_id, fecha_hora, solicitud_id, cuota_confirmada
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                socio_id,
                fecha_hora.isoformat(),
                solicitud_id,
                int(cuota_confirmada),
            ),
        )