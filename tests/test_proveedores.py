import sqlite3
import unittest
from contextlib import contextmanager

from persistencia.archivos import RepositorioArchivos
from servicios.gimnasio import ReglaGimnasio
from servicios.proveedores import ServicioProveedores


class OperacionesMemoria:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("""
            CREATE TABLE incidencias (
                id INTEGER PRIMARY KEY,
                equipo TEXT NOT NULL,
                ubicacion TEXT NOT NULL,
                descripcion TEXT NOT NULL,
                fecha TEXT NOT NULL,
                estado TEXT NOT NULL DEFAULT 'Pendiente'
            )
        """)

    @contextmanager
    def escritura(self):
        with self.db:
            yield self.db

    def consultar(self, sql, argumentos=()):
        return [
            dict(fila)
            for fila in self.db.execute(sql, argumentos).fetchall()
        ]


class SolicitudesProveedorTests(unittest.TestCase):
    def test_elimina_solicitud_y_rechaza_un_identificador_inexistente(self):
        repositorio = RepositorioArchivos(OperacionesMemoria())
        repositorio.inicializar()
        servicio = ServicioProveedores(repositorio)
        servicio.registrar(
            "Solicitar presupuesto",
            "Proveedor ejemplo",
            "",
            "Presupuesto anual",
            "Solicito información sobre precios.",
        )
        solicitud_id = repositorio.listar_solicitudes()[0]["id"]

        servicio.eliminar(solicitud_id)

        self.assertEqual(repositorio.listar_solicitudes(), [])
        with self.assertRaisesRegex(ReglaGimnasio, "ya no existe"):
            servicio.eliminar(solicitud_id)


if __name__ == "__main__":
    unittest.main()
