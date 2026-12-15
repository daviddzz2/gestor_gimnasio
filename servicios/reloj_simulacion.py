from datetime import datetime, timedelta
from time import monotonic
from zoneinfo import ZoneInfo


ZONA = ZoneInfo("Europe/Madrid")
VELOCIDADES = {
    5 * 60: "5 minutos",
    15 * 60: "15 minutos",
    30 * 60: "30 minutos",
    60 * 60: "1 hora",
    24 * 60 * 60: "1 día",
}


class RelojSimulacion:
    def __init__(self, ahora_real=None, reloj_monotonico=monotonic):
        self._ahora_real = ahora_real or (lambda: datetime.now(ZONA))
        self._reloj_monotonico = reloj_monotonico
        self._activa = False
        self._en_marcha = False
        self._velocidad = 15 * 60
        self._base_simulada = self._ahora_real()
        self._base_monotonica = self._reloj_monotonico()

    @property
    def activa(self):
        return self._activa

    @property
    def en_marcha(self):
        return self._en_marcha

    @property
    def velocidad(self):
        return self._velocidad

    def ahora(self):
        if not self._activa:
            return self._ahora_real()
        if not self._en_marcha:
            return self._base_simulada
        segundos = (self._reloj_monotonico() - self._base_monotonica) * self._velocidad
        return self._base_simulada + timedelta(seconds=segundos)

    def iniciar(self):
        if not self._activa:
            self._base_simulada = self._ahora_real()
            self._activa = True
        else:
            self._base_simulada = self.ahora()
        self._base_monotonica = self._reloj_monotonico()
        self._en_marcha = True

    def pausar(self):
        if self._activa and self._en_marcha:
            self._base_simulada = self.ahora()
            self._en_marcha = False

    def usar_tiempo_real(self):
        self._activa = False
        self._en_marcha = False
        self._base_simulada = self._ahora_real()
        self._base_monotonica = self._reloj_monotonico()

    def cambiar_velocidad(self, velocidad):
        if (
            not isinstance(velocidad, int)
            or isinstance(velocidad, bool)
            or velocidad not in VELOCIDADES
        ):
            raise ValueError(f"Velocidad no permitida: {velocidad}")
        if self._activa and self._en_marcha:
            self._base_simulada = self.ahora()
            self._base_monotonica = self._reloj_monotonico()
        self._velocidad = velocidad
