from persistencia.operaciones import Operaciones


class RepositorioArchivos:
    def __init__(self, operaciones: Operaciones):
        self.operaciones = operaciones

    def inicializar(self):
        with self.operaciones.escritura() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS fotos_socios (
                    socio_id INTEGER PRIMARY KEY REFERENCES socios(id),
                    imagen BLOB NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS solicitudes_proveedor (
                    id INTEGER PRIMARY KEY, tipo TEXT NOT NULL, proveedor TEXT NOT NULL,
                    correo TEXT, asunto TEXT NOT NULL, descripcion TEXT NOT NULL,
                    cantidad INTEGER, incidencia_id INTEGER REFERENCES incidencias(id),
                    imagen BLOB, fecha TEXT NOT NULL
                )
            """)

    def foto_socio(self, socio_id):
        filas = self.operaciones.consultar(
            "SELECT imagen FROM fotos_socios WHERE socio_id=?", (socio_id,)
        )
        return filas[0]["imagen"] if filas else None

    def guardar_foto(self, socio_id, imagen):
        with self.operaciones.escritura() as db:
            db.execute(
                """INSERT INTO fotos_socios(socio_id,imagen) VALUES (?,?)
                   ON CONFLICT(socio_id) DO UPDATE SET imagen=excluded.imagen""",
                (socio_id, imagen),
            )

    def listar_solicitudes(self):
        return self.operaciones.consultar(
            """SELECT p.*, i.equipo, i.ubicacion, i.estado AS estado_incidencia
               FROM solicitudes_proveedor p LEFT JOIN incidencias i ON i.id=p.incidencia_id
               ORDER BY p.id DESC"""
        )

    def guardar_solicitud(self, datos, incidencia=None):
        with self.operaciones.escritura() as db:
            incidencia_id = None
            if incidencia:
                incidencia_id = db.execute(
                    "INSERT INTO incidencias(equipo,ubicacion,descripcion,fecha) VALUES (?,?,?,?)",
                    incidencia,
                ).lastrowid
            db.execute(
                """INSERT INTO solicitudes_proveedor(
                   tipo,proveedor,correo,asunto,descripcion,cantidad,imagen,fecha,incidencia_id
                   ) VALUES (?,?,?,?,?,?,?,?,?)""",
                (*datos, incidencia_id),
            )

    def eliminar_solicitud(self, solicitud_id):
        with self.operaciones.escritura() as db:
            cursor = db.execute(
                   "DELETE FROM solicitudes_proveedor WHERE id=?", (solicitud_id,)
            )
        return cursor.rowcount > 0