import sqlite3
from pathlib import Path


RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
RUTA_BASE_DATOS = RAIZ_PROYECTO / "datos" / "gimnasio.db"


def conectar(ruta: Path = RUTA_BASE_DATOS) -> sqlite3.Connection:
    """Abre una conexión SQLite con las claves foráneas activadas."""
    conexion = sqlite3.connect(ruta)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion


def inicializar_base_datos(ruta: Path = RUTA_BASE_DATOS) -> None:
    """Crea el directorio de datos y las tablas iniciales del gestor."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    conexion = conectar(ruta)

    try:
        conexion.executescript(
            """
            BEGIN;

            CREATE TABLE IF NOT EXISTS socios (
                id INTEGER PRIMARY KEY,
                numero TEXT NOT NULL UNIQUE,
                nombre TEXT NOT NULL,
                contacto TEXT NOT NULL,
                fecha_alta TEXT NOT NULL,
                activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
            );

            CREATE TABLE IF NOT EXISTS cuotas (
                id INTEGER PRIMARY KEY,
                socio_id INTEGER NOT NULL REFERENCES socios(id),
                importe_centimos INTEGER NOT NULL CHECK (importe_centimos > 0),
                fecha_pago TEXT NOT NULL,
                inicio_periodo TEXT NOT NULL,
                fin_periodo TEXT NOT NULL,
                CHECK (fin_periodo >= inicio_periodo)
            );

            CREATE INDEX IF NOT EXISTS idx_cuotas_socio_periodo
                ON cuotas (socio_id, inicio_periodo, fin_periodo);

            COMMIT;
            """
        )
    except sqlite3.Error:
        conexion.rollback()
        raise
    finally:
        conexion.close()