import sqlite3
import unittest
from contextlib import contextmanager

from servicios.bienestar import CatalogoNutricion, generar_menu
from servicios.gimnasio import ReglaGimnasio


class RepositorioNutricionMemoria:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript("""
            CREATE TABLE socios (id INTEGER PRIMARY KEY);
            INSERT INTO socios(id) VALUES (1);
            CREATE TABLE dietas_semanales (
                id INTEGER PRIMARY KEY,
                socio_id INTEGER NOT NULL REFERENCES socios(id),
                objetivo TEXT NOT NULL,
                preferencia TEXT NOT NULL,
                comidas INTEGER NOT NULL CHECK(comidas IN (3,4)),
                contenido TEXT NOT NULL,
                creado TEXT NOT NULL
            );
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


class CatalogoNutricionTests(unittest.TestCase):
    def test_guarda_y_recupera_menu_semanal_en_la_ficha_del_socio(self):
        repositorio = RepositorioNutricionMemoria()
        catalogo = CatalogoNutricion(repositorio)
        menu = generar_menu("Equilibrado", "Vegetal", 4)

        catalogo.guardar_menu(1, "Equilibrado", "Vegetal", 4, menu)

        planes = catalogo.menus_socio(1)
        self.assertEqual(len(planes), 1)
        self.assertEqual(planes[0]["objetivo"], "Equilibrado")
        self.assertEqual(planes[0]["preferencia"], "Vegetal")
        self.assertEqual(planes[0]["comidas"], 4)
        self.assertEqual(planes[0]["menu"], menu)

    def test_no_asocia_un_plan_a_un_socio_inexistente(self):
        catalogo = CatalogoNutricion(RepositorioNutricionMemoria())

        with self.assertRaisesRegex(ReglaGimnasio, "socio registrado"):
            catalogo.guardar_menu(
                999,
                "Equilibrado",
                "Omnívoro",
                3,
                generar_menu("Equilibrado", "Omnívoro", 3),
            )


if __name__ == "__main__":
    unittest.main()
