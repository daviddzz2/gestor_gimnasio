import unittest
from datetime import date, datetime, timedelta
import random
import sqlite3
from contextlib import contextmanager
from unittest.mock import patch

from servicios.gimnasio import Gimnasio
from servicios.reloj_simulacion import RelojSimulacion, VELOCIDADES, ZONA
from persistencia.datos_presentacion import asegurar_cuotas_iniciales
from servicios.bienestar import detalles_inicio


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

    def consultar(self, sql, argumentos=()):
        return [dict(fila) for fila in self.db.execute(sql, argumentos)]

    @contextmanager
    def escritura(self):
        with self.db:
            yield self.db


class RepositorioEntradasMemoria:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE socios (
                id INTEGER PRIMARY KEY, activo INTEGER, nombre TEXT, numero TEXT
            );
            CREATE TABLE entradas_gimnasio (
                id INTEGER PRIMARY KEY, socio_id INTEGER, fecha_hora TEXT, solicitud_id TEXT,
                cuota_confirmada INTEGER, salida_estimada TEXT, simulada INTEGER
            );
        """)
        self.db.executemany(
            "INSERT INTO socios VALUES (?, 1, ?, ?)",
            [(socio_id, f"Socio {socio_id}", str(socio_id)) for socio_id in range(1, 31)],
        )
        self.db.commit()

    def consultar(self, sql, argumentos=()):
        return [dict(fila) for fila in self.db.execute(sql, argumentos)]

    @contextmanager
    def escritura(self):
        with self.db:
            yield self.db


class RepositorioCuotasMemoria:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE socios (id INTEGER PRIMARY KEY, activo INTEGER);
            CREATE TABLE cuotas (
                socio_id INTEGER, importe_centimos INTEGER, fecha_pago TEXT,
                inicio_periodo TEXT, fin_periodo TEXT
            );
        """)
        self.db.executemany(
            "INSERT INTO socios VALUES (?, ?)", [(1, 1), (2, 1), (3, 0)]
        )
        self.db.commit()

    @contextmanager
    def escritura(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield self.db
        except Exception:
            self.db.rollback()
            raise
        else:
            self.db.commit()


class GimnasioRecepcionMemoria:
    def __init__(self):
        self.momento = datetime(2026, 12, 15, 23, 58, tzinfo=ZONA)
        self.registros = [
            {"fecha_hora": "2026-12-15T23:59:00+01:00", "numero": "1001", "nombre": "Ana"},
            {"fecha_hora": "2026-12-16T00:01:00+01:00", "numero": "1001", "nombre": "Ana"},
        ]
        self.repo = self

    def ahora(self):
        return self.momento

    def socios(self):
        return [{"id": 1, "numero": "1001", "nombre": "Ana", "activo": 1}]

    def consultar(self, sql):
        self.ultima_consulta = sql
        return []

    def _cobertura(self, cuotas, hoy):
        return Gimnasio._cobertura(cuotas, hoy)

    @staticmethod
    def _fecha_entrada(valor):
        return Gimnasio._fecha_entrada(valor)

    def entradas(self, desde, hasta):
        return [
            fila.copy() for fila in self.registros
            if desde <= fila["fecha_hora"][:10] <= hasta
        ]

    def sesiones(self, desde, hasta):
        self.periodo_sesiones = (desde, hasta)
        return []


class RelojSimulacionTests(unittest.TestCase):
    def setUp(self):
        self.instante_real = [datetime(2026, 12, 15, 9, 0, tzinfo=ZONA)]
        self.tiempo_monotonico = [0.0]
        self.reloj = RelojSimulacion(
            lambda: self.instante_real[0],
            lambda: self.tiempo_monotonico[0],
        )

    def test_velocidad_de_cinco_minutos_disponible(self):
        self.assertEqual(VELOCIDADES[5 * 60], "5 minutos")

    def test_cuotas_iniciales_se_crean_una_vez_para_socios_activos(self):
        repositorio = RepositorioCuotasMemoria()
        hoy = date(2026, 12, 15)

        creadas = asegurar_cuotas_iniciales(repositorio, hoy)
        filas = repositorio.db.execute(
            "SELECT socio_id, inicio_periodo, fin_periodo FROM cuotas"
        ).fetchall()

        self.assertEqual(creadas, 6)
        self.assertEqual(len(filas), 6)
        self.assertEqual(
            {fila["socio_id"] for fila in filas},
            {1, 2},
        )
        self.assertEqual(asegurar_cuotas_iniciales(repositorio, hoy), 0)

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

    def test_entradas_simuladas_actualizan_el_aforo_y_el_historial(self):
        repositorio = RepositorioEntradasMemoria()
        momento = [datetime(2026, 12, 15, 9, 0, tzinfo=ZONA)]
        gimnasio = Gimnasio(repositorio, lambda: momento[0])

        self.assertEqual(
            gimnasio.procesar_entradas_simuladas(random.Random(7)), 0
        )
        momento[0] += timedelta(days=1)
        cantidad = gimnasio.procesar_entradas_simuladas(random.Random(7))

        self.assertGreater(cantidad, 0)
        filas = repositorio.consultar(
            "SELECT * FROM entradas_gimnasio ORDER BY fecha_hora"
        )
        self.assertEqual(len(filas), cantidad)
        self.assertTrue(all(fila["simulada"] == 1 for fila in filas))
        entradas_por_dia = {}
        socios_por_dia = set()
        for fila in filas:
            dia = fila["fecha_hora"][:10]
            entradas_por_dia[dia] = entradas_por_dia.get(dia, 0) + 1
            socio_dia = (dia, fila["socio_id"])
            self.assertNotIn(socio_dia, socios_por_dia)
            socios_por_dia.add(socio_dia)
        self.assertTrue(all(cantidad <= 30 for cantidad in entradas_por_dia.values()))
        ultima_entrada = datetime.fromisoformat(filas[-1]["fecha_hora"])
        aforo = gimnasio.aforo_actual(ultima_entrada + timedelta(minutes=1))
        self.assertGreaterEqual(aforo, 1)

        historial = gimnasio.entradas_por_dia(
            (momento[0].date() - timedelta(days=1)).isoformat(),
            momento[0].date().isoformat(),
        )
        self.assertEqual(sum(fila["entradas"] for fila in historial), cantidad)
        self.assertEqual(
            gimnasio.procesar_entradas_simuladas(random.Random(8)), 0
        )

    def test_prevision_interna_modifica_el_ritmo_de_entradas_simuladas(self):
        repositorio = RepositorioEntradasMemoria()
        momento = [datetime(2026, 12, 15, 9, 0, tzinfo=ZONA)]
        gimnasio = Gimnasio(repositorio, lambda: momento[0])
        gimnasio.establecer_prevision_aforo([
            {"dia": "2026-12-15", "media": 30},
        ])
        self.assertEqual(gimnasio.procesar_entradas_simuladas(), 0)
        momento[0] += timedelta(hours=1)
        medias = []

        def observar_media(media, generador):
            medias.append(media)
            generador.random()
            return 0

        with patch.object(Gimnasio, "_poisson", staticmethod(observar_media)):
            gimnasio.procesar_entradas_simuladas(random.Random(7))

        self.assertEqual(medias, [2.0])

    def test_entrada_diaria_excluye_las_fechas_adyacentes(self):
        repositorio = RepositorioEntradasMemoria()
        fechas = (
            "2026-12-14T23:59:59+01:00",
            "2026-12-15T00:00:00+01:00",
            "2026-12-15T23:59:59+01:00",
            "2026-12-16T00:00:00+01:00",
        )
        repositorio.db.executemany(
            """INSERT INTO entradas_gimnasio(
                   socio_id,fecha_hora,solicitud_id,cuota_confirmada,simulada
               ) VALUES (?,?,?,?,0)""",
            [(1, fecha, f"prueba-{indice}", 0) for indice, fecha in enumerate(fechas)],
        )
        repositorio.db.commit()
        gimnasio = Gimnasio(repositorio)

        entradas = gimnasio.entradas("2026-12-15", "2026-12-15")

        self.assertEqual(
            [entrada["fecha_hora"] for entrada in entradas],
            [fechas[2], fechas[1]],
        )

    def test_contador_de_recepcion_se_reinicia_al_cambiar_el_dia_simulado(self):
        gimnasio = GimnasioRecepcionMemoria()

        gimnasio.momento = datetime(2026, 12, 15, 23, 58, tzinfo=ZONA)
        self.assertEqual(len(detalles_inicio(gimnasio)[1]), 0)
        gimnasio.momento = datetime(2026, 12, 15, 23, 59, tzinfo=ZONA)
        self.assertEqual(len(detalles_inicio(gimnasio)[1]), 1)

        gimnasio.momento = datetime(2026, 12, 16, 0, 0, tzinfo=ZONA)
        self.assertEqual(len(detalles_inicio(gimnasio)[1]), 0)
        gimnasio.momento = datetime(2026, 12, 16, 0, 1, tzinfo=ZONA)
        self.assertEqual(len(detalles_inicio(gimnasio)[1]), 1)

    def test_simulacion_no_repite_socio_que_ya_entro_ese_dia(self):
        repositorio = RepositorioEntradasMemoria()
        momento = [datetime(2026, 12, 15, 9, 0, tzinfo=ZONA)]
        gimnasio = Gimnasio(repositorio, lambda: momento[0])

        self.assertEqual(
            gimnasio.procesar_entradas_simuladas(random.Random(1)), 0
        )
        with repositorio.db:
            repositorio.db.execute(
                """INSERT INTO entradas_gimnasio(
                       socio_id,fecha_hora,solicitud_id,cuota_confirmada,simulada
                   ) VALUES (1,'2026-12-15T08:00:00+01:00','manual-1',0,0)"""
            )
        momento[0] += timedelta(days=1)

        gimnasio.procesar_entradas_simuladas(random.Random(7))
        filas = repositorio.consultar(
            "SELECT socio_id,fecha_hora FROM entradas_gimnasio"
        )
        socios_por_dia = set()
        for fila in filas:
            clave = (fila["fecha_hora"][:10], fila["socio_id"])
            self.assertNotIn(clave, socios_por_dia)
            socios_por_dia.add(clave)


if __name__ == "__main__":
    unittest.main()
