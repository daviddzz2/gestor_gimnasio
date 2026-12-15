import unittest
from datetime import date

from modelos.socio import Socio
from servicios.socios_cuotas import ServicioSociosCuotas


class RepositorioSociosMemoria:
    def __init__(self, socios=()):
        self.socios = list(socios)
        self.cuota_guardada = None

    def listar_socios(self):
        return self.socios

    def guardar_cuota(self, cuota):
        self.cuota_guardada = cuota
        return cuota


class ServicioSociosCuotasTests(unittest.TestCase):
    def test_lista_socios_en_orden_espanol_sin_ignorar_tildes(self):
        socios = [
            Socio("1005", "Zoe", "", date(2026, 1, 1), id=5),
            Socio("1004", "Ñora", "", date(2026, 1, 1), id=4),
            Socio("1003", "Nerea", "", date(2026, 1, 1), id=3),
            Socio("1002", "Érica", "", date(2026, 1, 1), id=2),
            Socio("1001", "Álvaro", "", date(2026, 1, 1), id=1),
        ]
        servicio = ServicioSociosCuotas(RepositorioSociosMemoria(socios))

        resultado = servicio.listar_socios()

        self.assertEqual(
            [socio.nombre for socio in resultado],
            ["Álvaro", "Érica", "Nerea", "Ñora", "Zoe"],
        )

    def test_registra_periodo_alejado_de_la_fecha_de_pago(self):
        repositorio = RepositorioSociosMemoria()
        servicio = ServicioSociosCuotas(repositorio)

        cuota = servicio.registrar_pago(
            socio_id=1,
            importe="29,90",
            fecha_pago=date(2026, 12, 15),
            inicio_periodo=date(2027, 1, 31),
            fin_periodo=date(2027, 2, 28),
        )

        self.assertEqual(cuota.inicio_periodo, date(2027, 1, 31))
        self.assertEqual(cuota.fin_periodo, date(2027, 2, 28))
        self.assertIs(repositorio.cuota_guardada, cuota)


if __name__ == "__main__":
    unittest.main()
