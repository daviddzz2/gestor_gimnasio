import unittest

from servicios.bienestar import (
    DIAS_ENTRENAMIENTO, DIAS_SEMANA, LUGARES_ENTRENAMIENTO, MINUTOS_SESION,
    NIVELES_RUTINA, RUTINAS, generar_menu, generar_rutina,
)


class BienestarTests(unittest.TestCase):
    def test_todas_las_combinaciones_de_menu_generan_siete_dias(self):
        for objetivo in (
            "Equilibrado",
            "Ganar masa muscular",
            "Mejorar hábitos y perder peso",
        ):
            for preferencia in ("Omnívoro", "Vegetal"):
                with self.subTest(objetivo=objetivo, preferencia=preferencia):
                    menu = generar_menu(objetivo, preferencia, 3)
                    self.assertEqual(len(menu), 7)
                    self.assertTrue(
                        all(
                            fila["desayuno"] and fila["comida"] and fila["cena"]
                            for fila in menu
                        )
                    )

    def test_menu_semanal_cambia_por_objetivo_preferencia_y_comidas(self):
        equilibrado = generar_menu("Equilibrado", "Omnívoro", 3)
        fuerza = generar_menu("Ganar masa muscular", "Omnívoro", 3)
        vegetal = generar_menu("Equilibrado", "Vegetal", 3)
        cuatro_comidas = generar_menu("Equilibrado", "Vegetal", 4)

        self.assertEqual([fila["dia"] for fila in equilibrado], list(DIAS_SEMANA))
        self.assertTrue(all(len(fila) == 4 for fila in equilibrado))
        self.assertNotEqual(equilibrado[0]["comida"], fuerza[0]["comida"])
        self.assertNotEqual(equilibrado[0]["desayuno"], vegetal[0]["desayuno"])
        self.assertTrue(all("merienda" not in fila for fila in vegetal))
        self.assertTrue(all("merienda" in fila for fila in cuatro_comidas))
        self.assertEqual(len({fila["merienda"] for fila in cuatro_comidas}), 7)

    def test_rutina_completa_la_semana_con_descansos_segun_frecuencia(self):
        for frecuencia in DIAS_ENTRENAMIENTO:
            with self.subTest(frecuencia=frecuencia):
                rutina = generar_rutina(
                    "Ganar masa / fuerza", "Principiante", frecuencia, 45, "Gimnasio"
                )
                self.assertEqual([dia["dia"] for dia in rutina], list(DIAS_SEMANA))
                self.assertEqual(
                    sum(not dia["descanso"] for dia in rutina), frecuencia
                )
                self.assertEqual(
                    sum(dia["descanso"] for dia in rutina), 7 - frecuencia
                )
                self.assertTrue(
                    all(dia["ejercicios"] for dia in rutina if not dia["descanso"])
                )
                self.assertTrue(
                    all(not dia["ejercicios"] for dia in rutina if dia["descanso"])
                )

    def test_parametros_de_rutina_modifican_sesiones_y_ejercicios(self):
        base = generar_rutina(
            "Ganar masa / fuerza", "Principiante", 3, 30, "Gimnasio"
        )
        nivel = generar_rutina(
            "Ganar masa / fuerza", "Intermedio", 3, 30, "Gimnasio"
        )
        duracion = generar_rutina(
            "Ganar masa / fuerza", "Principiante", 3, 45, "Gimnasio"
        )
        casa = generar_rutina(
            "Ganar masa / fuerza", "Principiante", 3, 30, "Casa"
        )
        objetivo = generar_rutina(
            "Glúteos", "Principiante", 3, 30, "Gimnasio"
        )
        frecuencia = generar_rutina(
            "Ganar masa / fuerza", "Principiante", 2, 30, "Gimnasio"
        )

        self.assertIn("2 ×", base[0]["ejercicios"][0]["dosis"])
        self.assertIn("3 ×", nivel[0]["ejercicios"][0]["dosis"])
        self.assertEqual(len(duracion[0]["ejercicios"]), 4)
        self.assertNotEqual(base[0]["ejercicios"], casa[0]["ejercicios"])
        self.assertNotEqual(base[0]["ejercicios"], objetivo[0]["ejercicios"])
        self.assertEqual(sum(not dia["descanso"] for dia in frecuencia), 2)

    def test_todas_las_nuevas_respuestas_generan_una_semana_valida(self):
        for objetivo in RUTINAS:
            for nivel in NIVELES_RUTINA:
                for dias in DIAS_ENTRENAMIENTO:
                    for minutos in (MINUTOS_SESION[0], MINUTOS_SESION[-1]):
                        for lugar in LUGARES_ENTRENAMIENTO:
                            with self.subTest(
                                objetivo=objetivo,
                                nivel=nivel,
                                dias=dias,
                                minutos=minutos,
                                lugar=lugar,
                            ):
                                semana = generar_rutina(
                                    objetivo, nivel, dias, minutos, lugar
                                )
                                self.assertEqual(len(semana), 7)
                                self.assertEqual(
                                    sum(not dia["descanso"] for dia in semana),
                                    dias,
                                )

    def test_nivel_avanzado_aumenta_series_y_exterior_usa_ejercicios_sin_maquinas(self):
        rutina = generar_rutina(
            "Ganar masa / fuerza", "Avanzado", 1, 90, "Aire libre"
        )
        ejercicios = rutina[2]["ejercicios"]

        self.assertTrue(all("5 ×" in ejercicio["dosis"] for ejercicio in ejercicios))
        self.assertIn(
            "Flexiones en pared",
            [ejercicio["nombre"] for ejercicio in ejercicios],
        )


if __name__ == "__main__":
    unittest.main()
