import csv
import io
import sqlite3
import unittest

from servicios.exportacion import (
    generar_csv_historico,
    preparar_historico_aforo,
    simular_prevision_aforo,
)
from servicios.gimnasio import Gimnasio


class GimnasioPrueba:
    def entradas_por_dia(self, desde, hasta):
        filas = [
            {"dia": "2026-06-01", "entradas": 4},
            {"dia": "2026-06-03", "entradas": 7},
        ]
        return [fila for fila in filas if desde <= fila["dia"] <= hasta]


class RepositorioClasesPrueba:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE actividades (id INTEGER PRIMARY KEY, nombre TEXT);
            CREATE TABLE sesiones (
                id INTEGER PRIMARY KEY, actividad_id INTEGER, inicio TEXT, cerrada INTEGER
            );
            CREATE TABLE socios (
                id INTEGER PRIMARY KEY, numero TEXT, nombre TEXT
            );
            CREATE TABLE reservas (
                id INTEGER PRIMARY KEY, sesion_id INTEGER, socio_id INTEGER,
                asistencia INTEGER
            );
            INSERT INTO actividades VALUES (1, 'Spinning');
            INSERT INTO sesiones VALUES (1, 1, '2026-06-02T18:00', 1);
            INSERT INTO sesiones VALUES (2, 1, '2026-06-03T18:00', 0);
            INSERT INTO socios VALUES (1, 'S001', 'Socio Ejemplo');
            INSERT INTO reservas VALUES (1, 1, 1, 1);
            INSERT INTO reservas VALUES (2, 2, 1, NULL);
        """)

    def consultar(self, sql, argumentos=()):
        return [
            dict(fila)
            for fila in self.db.execute(sql, argumentos).fetchall()
        ]


class ExportacionTests(unittest.TestCase):
    def test_prepara_historico_completando_dias_sin_entradas(self):
        historico = preparar_historico_aforo(
            GimnasioPrueba(), "2026-06-01", "2026-06-03"
        )

        self.assertEqual(
            historico,
            [
                {"dia": "2026-06-01", "entradas": 4},
                {"dia": "2026-06-02", "entradas": 0},
                {"dia": "2026-06-03", "entradas": 7},
            ],
        )

    def test_csv_aforo_incluye_cabecera_y_datos(self):
        contenido = generar_csv_historico(
            GimnasioPrueba(), "aforo", "2026-06-01", "2026-06-03"
        )
        filas = list(csv.reader(io.StringIO(contenido.decode("utf-8-sig"))))

        self.assertEqual(filas, [
            ["Fecha", "Personas que entraron"],
            ["2026-06-01", "4"],
            ["2026-06-02", "0"],
            ["2026-06-03", "7"],
        ])

    def test_prevision_por_dia_de_semana_y_percentiles(self):
        historico = [
            {
                "dia": f"2026-06-{dia:02}",
                "entradas": cantidad,
            }
            for dia, cantidad in enumerate((1, 2, 3, 4, 5, 6, 7), 1)
        ]

        previsiones = simular_prevision_aforo(
            historico, "2026-06-01", horizonte=7, escenarios=100, semilla=3
        )

        self.assertEqual(
            [fila["media"] for fila in previsiones],
            [2, 3, 4, 5, 6, 7, 1],
        )
        self.assertTrue(all(
            fila["p10"] == fila["media"] == fila["p90"]
            for fila in previsiones
        ))

    def test_prevision_simula_variabilidad_del_historico(self):
        historico = [
            {"dia": "2026-06-02", "entradas": 0},
            {"dia": "2026-06-09", "entradas": 10},
        ]

        previsiones = simular_prevision_aforo(
            historico, "2026-06-15", horizonte=1, escenarios=1000, semilla=1
        )

        self.assertEqual(previsiones[0]["p10"], 0)
        self.assertEqual(previsiones[0]["p90"], 10)
        self.assertGreater(previsiones[0]["media"], 4)
        self.assertLess(previsiones[0]["media"], 6)

    def test_prevision_rechaza_historico_sin_entradas(self):
        with self.assertRaisesRegex(ValueError, "No hay entradas históricas"):
            simular_prevision_aforo(
                [{"dia": "2026-06-01", "entradas": 0}],
                "2026-06-01",
                escenarios=100,
            )

    def test_exportacion_de_asistencias_incluye_solo_sesiones_cerradas(self):
        gimnasio = Gimnasio(RepositorioClasesPrueba())

        filas = gimnasio.asistencias_clases("2026-06-01", "2026-06-03")

        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0]["actividad"], "Spinning")
        self.assertEqual(filas[0]["socio"], "Socio Ejemplo")
        self.assertEqual(filas[0]["asistencia"], "Asistió")

    def test_csv_asistencias_incluye_socio_y_estado(self):
        gimnasio = Gimnasio(RepositorioClasesPrueba())
        contenido = generar_csv_historico(
            gimnasio, "asistencias", "2026-06-01", "2026-06-03"
        )
        filas = list(csv.reader(io.StringIO(contenido.decode("utf-8-sig"))))

        self.assertEqual(filas[1], [
            "2026-06-02T18:00",
            "Spinning",
            "S001",
            "Socio Ejemplo",
            "Asistió",
        ])


if __name__ == "__main__":
    unittest.main()
