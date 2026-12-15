import csv
import io
import sqlite3
import unittest

from servicios.exportacion import (
    generar_csv_aforo_historico,
    preparar_historico_aforo,
    simular_prevision_aforo,
)
from servicios.gimnasio import Gimnasio


class RepositorioAforoPrueba:
    def __init__(self, entradas=()):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.execute("""
            CREATE TABLE entradas_gimnasio (
                socio_id INTEGER NOT NULL,
                fecha_hora TEXT NOT NULL
            )
        """)
        self.db.executemany(
            "INSERT INTO entradas_gimnasio(socio_id,fecha_hora) VALUES (?,?)",
            entradas,
        )
        self.db.commit()

    def consultar(self, sql, argumentos=()):
        return [
            dict(fila)
            for fila in self.db.execute(sql, argumentos).fetchall()
        ]


class ExportacionTests(unittest.TestCase):
    def test_csv_exporta_todo_el_historico_y_completa_los_dias_sin_entradas(self):
        gimnasio = Gimnasio(RepositorioAforoPrueba([
            (1, "2026-06-01T10:00"),
            (1, "2026-06-01T12:00"),
            (2, "2026-06-01T13:00"),
            (3, "2026-06-03T18:00"),
        ]))

        contenido = generar_csv_aforo_historico(gimnasio)
        filas = list(csv.reader(io.StringIO(contenido.decode("utf-8-sig"))))

        self.assertEqual(filas, [
            ["Fecha", "Personas que entraron"],
            ["2026-06-01", "2"],
            ["2026-06-02", "0"],
            ["2026-06-03", "1"],
        ])

    def test_csv_sin_entradas_incluye_solo_la_cabecera(self):
        contenido = generar_csv_aforo_historico(
            Gimnasio(RepositorioAforoPrueba())
        )
        filas = list(csv.reader(io.StringIO(contenido.decode("utf-8-sig"))))

        self.assertEqual(filas, [["Fecha", "Personas que entraron"]])

    def test_prepara_historico_completando_dias_sin_entradas(self):
        gimnasio = Gimnasio(RepositorioAforoPrueba([
            (1, "2026-06-01T10:00"),
            (2, "2026-06-03T18:00"),
        ]))

        historico = preparar_historico_aforo(
            gimnasio, "2026-06-01", "2026-06-03"
        )

        self.assertEqual(
            historico,
            [
                {"dia": "2026-06-01", "entradas": 1},
                {"dia": "2026-06-02", "entradas": 0},
                {"dia": "2026-06-03", "entradas": 1},
            ],
        )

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


if __name__ == "__main__":
    unittest.main()
