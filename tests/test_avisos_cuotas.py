import unittest
from datetime import date

from modelos.cuota import Cuota
from modelos.socio import Socio
from servicios.socios_cuotas import ServicioSociosCuotas


class RepositorioAvisosMemoria:
    def __init__(self):
        self.socios = [
            Socio("1001", "Por vencer", "", date(2026, 1, 1), id=1),
            Socio("1002", "Con periodo continuo", "", date(2026, 1, 1), id=2),
            Socio("1003", "Vencida", "", date(2026, 1, 1), id=3),
            Socio("1004", "Futura", "", date(2026, 1, 1), id=4),
            Socio("1005", "Sin cuota", "", date(2026, 1, 1), id=5),
            Socio("1006", "No próxima", "", date(2026, 1, 1), id=6),
            Socio(
                "1007", "Inactivo", "", date(2026, 1, 1), activo=False, id=7
            ),
        ]
        self.cuotas = {
            1: [self._cuota(1, "2026-12-01", "2026-12-18")],
            2: [
                self._cuota(2, "2026-12-01", "2026-12-16"),
                self._cuota(2, "2026-12-17", "2027-01-10"),
            ],
            3: [self._cuota(3, "2026-11-01", "2026-12-14")],
            4: [self._cuota(4, "2026-12-20", "2027-01-19")],
            6: [self._cuota(6, "2026-12-01", "2027-01-10")],
            7: [self._cuota(7, "2026-12-01", "2026-12-18")],
        }

    @staticmethod
    def _cuota(socio_id, inicio, fin):
        return Cuota(
            socio_id=socio_id,
            importe_centimos=3990,
            fecha_pago=date(2026, 12, 1),
            inicio_periodo=date.fromisoformat(inicio),
            fin_periodo=date.fromisoformat(fin),
        )

    def listar_socios(self):
        return self.socios

    def listar_cuotas_de_socio(self, socio_id):
        return self.cuotas.get(socio_id, [])


class AvisosCuotasTests(unittest.TestCase):
    def test_incluye_vencimientos_cercanos_y_cuotas_sin_cobertura(self):
        servicio = ServicioSociosCuotas(RepositorioAvisosMemoria())

        avisos = servicio.listar_avisos_cuotas(date(2026, 12, 15))

        self.assertEqual(
            avisos,
            [
                {
                    "numero": "1001",
                    "nombre": "Por vencer",
                    "motivo": "Cuota próxima a vencer · 18/12/2026",
                },
                {
                    "numero": "1003",
                    "nombre": "Vencida",
                    "motivo": "Cuota vencida",
                },
                {
                    "numero": "1004",
                    "nombre": "Futura",
                    "motivo": "Cuota aún no iniciada",
                },
                {
                    "numero": "1005",
                    "nombre": "Sin cuota",
                    "motivo": "Sin cuota registrada",
                },
            ],
        )


if __name__ == "__main__":
    unittest.main()
