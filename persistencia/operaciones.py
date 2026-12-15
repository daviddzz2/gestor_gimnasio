from contextlib import closing, contextmanager

from persistencia.base_datos import conectar


class Operaciones:
    """Acceso SQLite para la agenda, las entradas y el seguimiento."""

    @contextmanager
    def escritura(self):
        with closing(conectar()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    def consultar(self, sql, argumentos=()):
        with closing(conectar()) as db:
            return [dict(fila) for fila in db.execute(sql, argumentos)]

    def inicializar(self):
        with closing(conectar()) as db:
            db.executescript("""
                BEGIN;
                CREATE TABLE IF NOT EXISTS entrenadores (
                    id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, especialidad TEXT NOT NULL,
                    activo INTEGER NOT NULL DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS rutinas (
                    id INTEGER PRIMARY KEY, socio_id INTEGER NOT NULL REFERENCES socios(id),
                    entrenador_id INTEGER NOT NULL REFERENCES entrenadores(id),
                    objetivo TEXT NOT NULL, ejercicios TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS dietas_semanales (
                    id INTEGER PRIMARY KEY,
                    socio_id INTEGER NOT NULL REFERENCES socios(id),
                    objetivo TEXT NOT NULL,
                    preferencia TEXT NOT NULL,
                    comidas INTEGER NOT NULL CHECK(comidas IN (3,4)),
                    contenido TEXT NOT NULL,
                    creado TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS dietas_socio_fecha
                    ON dietas_semanales(socio_id, creado DESC);
                CREATE TABLE IF NOT EXISTS actividades (
                    id INTEGER PRIMARY KEY, nombre TEXT NOT NULL UNIQUE
                );
                CREATE TABLE IF NOT EXISTS sesiones (
                    id INTEGER PRIMARY KEY,
                    actividad_id INTEGER NOT NULL REFERENCES actividades(id),
                    entrenador_id INTEGER NOT NULL REFERENCES entrenadores(id),
                    inicio TEXT NOT NULL, fin TEXT NOT NULL, sala TEXT NOT NULL COLLATE NOCASE,
                    aforo INTEGER NOT NULL CHECK(aforo > 0),
                    cerrada INTEGER NOT NULL DEFAULT 0, CHECK(fin > inicio)
                );
                CREATE TABLE IF NOT EXISTS reservas (
                    id INTEGER PRIMARY KEY,
                    sesion_id INTEGER NOT NULL REFERENCES sesiones(id),
                    socio_id INTEGER NOT NULL REFERENCES socios(id),
                    estado TEXT NOT NULL CHECK(estado IN ('Confirmada','En espera','Cancelada')),
                    asistencia INTEGER CHECK(asistencia IN (0,1)),
                    solicitada TEXT NOT NULL, cancelada TEXT,
                    UNIQUE(sesion_id, socio_id)
                );
                CREATE TABLE IF NOT EXISTS movimientos_reserva (
                    id INTEGER PRIMARY KEY, reserva_id INTEGER NOT NULL REFERENCES reservas(id),
                    accion TEXT NOT NULL, fecha TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS solicitudes_espera (
                    id INTEGER PRIMARY KEY, reserva_id INTEGER NOT NULL REFERENCES reservas(id),
                    fecha TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS entradas_gimnasio (
                    id INTEGER PRIMARY KEY, socio_id INTEGER NOT NULL REFERENCES socios(id),
                    fecha_hora TEXT NOT NULL, solicitud_id TEXT NOT NULL UNIQUE,
                    cuota_confirmada INTEGER NOT NULL CHECK(cuota_confirmada IN (0,1)),
                    salida_estimada TEXT,
                    simulada INTEGER NOT NULL DEFAULT 0 CHECK(simulada IN (0,1))
                );
                CREATE TABLE IF NOT EXISTS mejoras (
                    id INTEGER PRIMARY KEY,
                    actividad_id INTEGER NOT NULL REFERENCES actividades(id),
                    descripcion TEXT NOT NULL, responsable TEXT NOT NULL, fecha TEXT NOT NULL,
                    estado TEXT NOT NULL DEFAULT 'Pendiente',
                    referencia_desde TEXT, referencia_hasta TEXT,
                    ocupacion_base REAL, sesiones_base INTEGER
                );
                CREATE TABLE IF NOT EXISTS incidencias (
                    id INTEGER PRIMARY KEY, equipo TEXT NOT NULL, ubicacion TEXT NOT NULL,
                    descripcion TEXT NOT NULL, fecha TEXT NOT NULL,
                    estado TEXT NOT NULL DEFAULT 'Pendiente', fecha_resolucion TEXT
                );
                CREATE INDEX IF NOT EXISTS reservas_sesion_estado ON reservas(sesion_id, estado);
                CREATE INDEX IF NOT EXISTS entradas_socio_fecha ON entradas_gimnasio(socio_id, fecha_hora);
                CREATE INDEX IF NOT EXISTS sesiones_inicio ON sesiones(inicio);
                COMMIT;
            """)
        with closing(conectar()) as db, db:
            columnas = {
                fila["name"] for fila in db.execute("PRAGMA table_info(entradas_gimnasio)")
            }
            if "salida_estimada" not in columnas:
                db.execute("ALTER TABLE entradas_gimnasio ADD COLUMN salida_estimada TEXT")
            if "simulada" not in columnas:
                db.execute(
                    """ALTER TABLE entradas_gimnasio
                       ADD COLUMN simulada INTEGER NOT NULL DEFAULT 0
                       CHECK(simulada IN (0,1))"""
                )