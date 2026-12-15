import unittest
from datetime import datetime
import random
import sqlite3
from contextlib import contextmanager

from servicios.gimnasio import Gimnasio
from servicios.reloj_simulacion import RelojSimulacion, ZONA


class RepositorioMemoria:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE sesiones (id INTEGER PRIMARY KEY, fin TEXT, cerrada INTEGER);
            CREATE TABLE reservas (
                id INTEGER PRIMARY KEY, sesion_id INTEGER, estado TEXT, asistencia INTEGER
            );
        """)

    @contextmanager
    def escritura(self):
        with self.db:
            yield self.db


class RelojSimulacionTests(unittest.TestCase):
    def setUp(self):
        self.instante_real = [datetime(2026, 12, 15, 9, 0, tzinfo=ZONA)]
        self.tiempo_monotonico = [0.0]
        self.reloj = RelojSimulacion(
            lambda: self.instante_real[0],
            lambda: self.tiempo_monotonico[0],
        )

    def test_avanza_a_velocidad_configurada_y_se_puede_pausar(self):
        self.reloj.iniciar()
        self.tiempo_monotonico[0] += 2
        esperado = datetime(2026, 12, 15, 9, 30, tzinfo=ZONA)
        self.assertEqual(self.reloj.ahora(), esperado)

        self.reloj.pausar()
        self.tiempo_monotonico[0] += 10
        self.assertEqual(self.reloj.ahora(), esperado)

    def test_cambiar_velocidad_y_volver_a_hora_real(self):
        self.reloj.iniciar()
        self.tiempo_monotonico[0] += 1
        self.reloj.cambiar_velocidad(30 * 60)
        self.tiempo_monotonico[0] += 3
        self.assertEqual(
            self.reloj.ahora(),
            datetime(2026, 12, 15, 10, 45, tzinfo=ZONA),
        )

        self.instante_real[0] = datetime(2026, 12, 15, 10, 0, tzinfo=ZONA)
        self.reloj.usar_tiempo_real()
        self.assertFalse(self.reloj.activa)
        self.assertEqual(self.reloj.ahora(), self.instante_real[0])

    def test_estado_de_sesion_depende_del_reloj_simulado(self):
        gimnasio = Gimnasio(None, self.reloj.ahora)
        sesion = {
            "inicio": "2026-12-15T09:30",
            "fin": "2026-12-15T10:30",
            "cerrada": 0,
        }

        self.assertEqual(gimnasio.estado_sesion(sesion), "Programada")
        self.reloj.iniciar()
        self.tiempo_monotonico[0] += 2.1
        self.assertEqual(gimnasio.estado_sesion(sesion), "En curso")
        self.tiempo_monotonico[0] += 4
        self.assertEqual(gimnasio.estado_sesion(sesion), "Pendiente de cierre")

    def test_asistencia_aleatoria_se_marca_al_terminar_la_sesion(self):
        repositorio = RepositorioMemoria()
        repositorio.db.execute(
            "INSERT INTO sesiones VALUES (1, '2026-12-15T10:00', 0)"
        )
        repositorio.db.executemany(
            "INSERT INTO reservas VALUES (?, 1, ?, NULL)",
            [(1, "Confirmada"), (2, "Confirmada"), (3, "En espera")],
        )
        momento = [datetime(2026, 12, 15, 9, 59, tzinfo=ZONA)]
        gimnasio = Gimnasio(
            repositorio,
            lambda: momento[0],
        )

        self.assertEqual(
            gimnasio.procesar_asistencias_automaticas(random.Random(1)),
            0,
        )
        self.assertEqual(
            repositorio.db.execute("SELECT cerrada FROM sesiones WHERE id=1").fetchone()[0],
            0,
        )
        momento[0] = datetime(2026, 12, 15, 10, 15, tzinfo=ZONA)
        self.assertEqual(
            gimnasio.procesar_asistencias_automaticas(random.Random(1)),
            1,
        )
        filas = repositorio.db.execute(
            "SELECT estado, asistencia FROM reservas ORDER BY id"
        ).fetchall()
        self.assertIn(filas[0]["asistencia"], (0, 1))
        self.assertIn(filas[1]["asistencia"], (0, 1))
        self.assertIsNone(filas[2]["asistencia"])
        self.assertEqual(
            gimnasio.procesar_asistencias_automaticas(random.Random(1)),
            0,
        )


if __name__ == "__main__":
    unittest.main()
