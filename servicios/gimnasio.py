import random
from datetime import date, datetime, timedelta
from math import exp
from uuid import uuid4
from zoneinfo import ZoneInfo

from modelos.cuota import DIAS_VENCIMIENTO, calcular_cobertura_cuota
from persistencia.operaciones import Operaciones


ZONA = ZoneInfo("Europe/Madrid")
BAJA_OCUPACION = 40
ALTA_OCUPACION = 85
MINIMO_SESIONES = 3
DIAS_SIN_VISITAS = 30


class ReglaGimnasio(ValueError):
    """Una operación incumple una regla del gimnasio."""


class ConfirmarCuota(ReglaGimnasio):
    """La entrada necesita confirmación de recepción."""


def ahora():
    return datetime.now(ZONA)


def instante():
    return ahora().isoformat(timespec="microseconds")


def requerido(valor, campo):
    valor = (valor or "").strip()
    if not valor:
        raise ReglaGimnasio(f"Completa el campo «{campo}».")
    return valor


def periodo(desde, hasta):
    try:
        inicio, fin = date.fromisoformat(desde or ""), date.fromisoformat(hasta or "")
    except ValueError as error:
        raise ReglaGimnasio("Introduce dos fechas válidas.") from error
    if fin < inicio:
        raise ReglaGimnasio("La fecha final debe ser igual o posterior a la inicial.")
    return inicio, fin


def fecha_hora(valor):
    try:
        resultado = datetime.fromisoformat(valor or "")
    except ValueError as error:
        raise ReglaGimnasio("Introduce fecha y hora válidas.") from error
    if not valor or "T" not in valor or resultado.tzinfo is not None:
        raise ReglaGimnasio("Indica la hora local de la sesión.")
    return resultado


class Gimnasio:
    def __init__(self, repositorio: Operaciones, reloj=None):
        self.repo = repositorio
        self._reloj = reloj or ahora
        self._ultimo_minuto_asistencia_automatica = None
        self._ultima_hora_entrada_simulada = None
        self._prevision_aforo = {}

    def ahora(self):
        return self._reloj()

    def socios(self):
        return self.repo.consultar(
            "SELECT id, numero, nombre, activo, fecha_alta FROM socios ORDER BY nombre"
        )

    def entrenadores(self):
        return self.repo.consultar("SELECT * FROM entrenadores ORDER BY nombre")

    def actividades(self):
        return self.repo.consultar("SELECT * FROM actividades ORDER BY nombre")

    def guardar_entrenador(self, nombre, especialidad, entrenador_id=None):
        datos = (requerido(nombre, "Nombre"), requerido(especialidad, "Especialidad"))
        with self.repo.escritura() as db:
            if entrenador_id is None:
                db.execute("INSERT INTO entrenadores(nombre, especialidad) VALUES (?,?)", datos)
            else:
                db.execute(
                    "UPDATE entrenadores SET nombre=?, especialidad=? WHERE id=?",
                    (*datos, entrenador_id),
                )

    @staticmethod
    def _exigir_socio_activo(db, socio_id):
        socio = db.execute("SELECT * FROM socios WHERE id=?", (socio_id,)).fetchone()
        if socio is None:
            raise ReglaGimnasio("Selecciona un socio registrado.")
        if not socio["activo"]:
            raise ReglaGimnasio("El socio está de baja.")
        return socio

    @staticmethod
    def _exigir_entrenador(db, entrenador_id):
        if not db.execute(
            "SELECT 1 FROM entrenadores WHERE id=? AND activo=1", (entrenador_id,)
        ).fetchone():
            raise ReglaGimnasio("Selecciona un entrenador activo.")

    def asignar_rutina(self, socio_id, entrenador_id, objetivo, ejercicios):
        objetivo = requerido(objetivo, "Objetivo")
        ejercicios = requerido(ejercicios, "Ejercicios")
        with self.repo.escritura() as db:
            self._exigir_socio_activo(db, socio_id)
            self._exigir_entrenador(db, entrenador_id)
            db.execute(
                "INSERT INTO rutinas(socio_id, entrenador_id, objetivo, ejercicios) VALUES (?,?,?,?)",
                (socio_id, entrenador_id, objetivo, ejercicios),
            )

    def rutinas(self, socio_id=None):
        return self.repo.consultar(
            """SELECT r.*, s.nombre AS socio, e.nombre AS entrenador
               FROM rutinas r JOIN socios s ON s.id=r.socio_id
               JOIN entrenadores e ON e.id=r.entrenador_id
               WHERE (? IS NULL OR r.socio_id=?) ORDER BY r.id DESC""",
            (socio_id, socio_id),
        )

    def crear_actividad(self, nombre):
        nombre = requerido(nombre, "Actividad")
        with self.repo.escritura() as db:
            if db.execute(
                "SELECT 1 FROM actividades WHERE nombre=? COLLATE NOCASE", (nombre,)
            ).fetchone():
                raise ReglaGimnasio("Ya existe una actividad con ese nombre.")
            db.execute("INSERT INTO actividades(nombre) VALUES (?)", (nombre,))

    def sesiones(self, desde, hasta, recientes_primero=False):
        inicio, fin = periodo(desde, hasta)
        orden = "DESC" if recientes_primero else "ASC"
        return self.repo.consultar(
            f"""SELECT s.*, a.nombre AS actividad, e.nombre AS entrenador,
                      (SELECT COUNT(*) FROM reservas r
                       WHERE r.sesion_id=s.id AND r.estado='Confirmada') AS ocupadas
               FROM sesiones s JOIN actividades a ON a.id=s.actividad_id
               JOIN entrenadores e ON e.id=s.entrenador_id
               WHERE s.inicio>=? AND s.inicio<? ORDER BY s.inicio {orden}, s.id {orden}""",
            (inicio.isoformat(), (fin + timedelta(days=1)).isoformat()),
        )

    def estado_sesion(self, sesion):
        if sesion["cerrada"]:
            return "Asistencia cerrada"
        momento = self.ahora().replace(tzinfo=None)
        if momento < fecha_hora(sesion["inicio"]):
            return "Programada"
        if momento < fecha_hora(sesion["fin"]):
            return "En curso"
        return "Pendiente de cierre"

    def guardar_sesion(self, actividad, entrenador, inicio, fin, sala, aforo, sesion_id=None):
        inicio_dt, fin_dt = fecha_hora(inicio), fecha_hora(fin)
        if fin_dt <= inicio_dt:
            raise ReglaGimnasio("La hora de fin debe ser posterior al inicio.")
        if inicio_dt.date() != fin_dt.date():
            raise ReglaGimnasio("La sesión debe comenzar y terminar el mismo día.")
        if aforo is None or aforo <= 0 or int(aforo) != aforo:
            raise ReglaGimnasio("El aforo debe ser un entero positivo.")
        sala = requerido(sala, "Sala")
        inicio, fin = inicio_dt.isoformat(timespec="minutes"), fin_dt.isoformat(timespec="minutes")
        with self.repo.escritura() as db:
            self._exigir_entrenador(db, entrenador)
            if not db.execute("SELECT 1 FROM actividades WHERE id=?", (actividad,)).fetchone():
                raise ReglaGimnasio("Selecciona una actividad.")
            if sesion_id is not None:
                anterior = self._sesion(db, sesion_id)
                if anterior["cerrada"]:
                    raise ReglaGimnasio("La asistencia de esta sesión ya está cerrada.")
                if aforo < self._confirmadas(db, sesion_id):
                    raise ReglaGimnasio("El aforo es menor que las reservas confirmadas.")
            if db.execute(
                """SELECT 1 FROM sesiones WHERE id<>? AND inicio<? AND fin>?
                   AND (entrenador_id=? OR sala=?)""",
                (sesion_id or 0, fin, inicio, entrenador, sala),
            ).fetchone():
                raise ReglaGimnasio("La sala o el entrenador ya están ocupados en ese horario.")
            datos = (actividad, entrenador, inicio, fin, sala, int(aforo))
            if sesion_id is None:
                db.execute(
                    "INSERT INTO sesiones(actividad_id,entrenador_id,inicio,fin,sala,aforo) VALUES (?,?,?,?,?,?)",
                    datos,
                )
            else:
                db.execute(
                    """UPDATE sesiones SET actividad_id=?, entrenador_id=?, inicio=?, fin=?,
                       sala=?, aforo=? WHERE id=?""",
                    (*datos, sesion_id),
                )
                if inicio_dt > self.ahora().replace(tzinfo=None):
                    self._promover(db, sesion_id, int(aforo))

    @staticmethod
    def _sesion(db, sesion_id):
        fila = db.execute("SELECT * FROM sesiones WHERE id=?", (sesion_id,)).fetchone()
        if fila is None:
            raise ReglaGimnasio("Selecciona una sesión.")
        return fila

    @staticmethod
    def _confirmadas(db, sesion_id):
        return db.execute(
            "SELECT COUNT(*) FROM reservas WHERE sesion_id=? AND estado='Confirmada'",
            (sesion_id,),
        ).fetchone()[0]

    def _promover(self, db, sesion_id, aforo):
        libres = aforo - self._confirmadas(db, sesion_id)
        if libres <= 0:
            return
        candidatos = db.execute(
            """SELECT r.id FROM reservas r JOIN socios s ON s.id=r.socio_id
               WHERE r.sesion_id=? AND r.estado='En espera' AND s.activo=1
               ORDER BY r.solicitada, r.id LIMIT ?""",
            (sesion_id, libres),
        )
        for candidato in candidatos:
            reserva_id = candidato["id"]
            db.execute("UPDATE reservas SET estado='Confirmada' WHERE id=?", (reserva_id,))
            self._movimiento(db, reserva_id, "Promovida")

    @staticmethod
    def _movimiento(db, reserva_id, accion):
        db.execute(
            "INSERT INTO movimientos_reserva(reserva_id,accion,fecha) VALUES (?,?,?)",
            (reserva_id, accion, instante()),
        )

    def reservar(self, sesion_id, socio_id):
        with self.repo.escritura() as db:
            sesion = self._sesion(db, sesion_id)
            self._exigir_socio_activo(db, socio_id)
            if (
                sesion["cerrada"]
                or fecha_hora(sesion["inicio"]) <= self.ahora().replace(tzinfo=None)
            ):
                raise ReglaGimnasio("Solo se pueden reservar sesiones futuras.")
            previa = db.execute(
                "SELECT id, estado FROM reservas WHERE sesion_id=? AND socio_id=?",
                (sesion_id, socio_id),
            ).fetchone()
            if previa and previa["estado"] != "Cancelada":
                raise ReglaGimnasio("Este socio ya tiene una solicitud para esta sesión.")
            self._promover(db, sesion_id, sesion["aforo"])
            estado = (
                "Confirmada" if self._confirmadas(db, sesion_id) < sesion["aforo"]
                else "En espera"
            )
            fecha = instante()
            if previa:
                reserva_id = previa["id"]
                db.execute(
                    "UPDATE reservas SET estado=?, solicitada=?, cancelada=NULL WHERE id=?",
                    (estado, fecha, reserva_id),
                )
            else:
                reserva_id = db.execute(
                    "INSERT INTO reservas(sesion_id,socio_id,estado,solicitada) VALUES (?,?,?,?)",
                    (sesion_id, socio_id, estado, fecha),
                ).lastrowid
            if estado == "En espera":
                db.execute(
                    "INSERT INTO solicitudes_espera(reserva_id,fecha) VALUES (?,?)",
                    (reserva_id, fecha),
                )
        return estado

    def reservas(self, sesion_id):
        return self.repo.consultar(
            """SELECT r.*, s.nombre, s.numero FROM reservas r JOIN socios s ON s.id=r.socio_id
               WHERE r.sesion_id=? ORDER BY r.solicitada, r.id""",
            (sesion_id,),
        )

    def cancelar(self, reserva_id):
        with self.repo.escritura() as db:
            reserva = db.execute("SELECT * FROM reservas WHERE id=?", (reserva_id,)).fetchone()
            if not reserva or reserva["estado"] == "Cancelada":
                raise ReglaGimnasio("Selecciona una reserva activa.")
            sesion = self._sesion(db, reserva["sesion_id"])
            if (
                sesion["cerrada"]
                or fecha_hora(sesion["inicio"]) <= self.ahora().replace(tzinfo=None)
            ):
                raise ReglaGimnasio("Solo se pueden cancelar reservas de sesiones futuras.")
            db.execute(
                "UPDATE reservas SET estado='Cancelada', cancelada=? WHERE id=?",
                (instante(), reserva_id),
            )
            self._movimiento(db, reserva_id, "Cancelada")
            if reserva["estado"] == "Confirmada":
                self._promover(db, sesion["id"], sesion["aforo"])

    def marcar_asistencia(self, reserva_id, asistio):
        with self.repo.escritura() as db:
            reserva = db.execute("SELECT * FROM reservas WHERE id=?", (reserva_id,)).fetchone()
            if not reserva or reserva["estado"] != "Confirmada":
                raise ReglaGimnasio("Selecciona una reserva confirmada.")
            sesion = self._sesion(db, reserva["sesion_id"])
            if (
                sesion["cerrada"]
                or fecha_hora(sesion["inicio"]) > self.ahora().replace(tzinfo=None)
            ):
                raise ReglaGimnasio("Registra la asistencia entre el comienzo y el cierre de la sesión.")
            db.execute("UPDATE reservas SET asistencia=? WHERE id=?", (int(asistio), reserva_id))

    def cerrar_asistencia(self, sesion_id):
        with self.repo.escritura() as db:
            sesion = self._sesion(db, sesion_id)
            if fecha_hora(sesion["fin"]) > self.ahora().replace(tzinfo=None):
                raise ReglaGimnasio("Espera a que termine la sesión.")
            if db.execute(
                """SELECT 1 FROM reservas WHERE sesion_id=? AND estado='Confirmada'
                   AND asistencia IS NULL""", (sesion_id,)
            ).fetchone():
                raise ReglaGimnasio("Marca la asistencia de todas las reservas confirmadas.")
            db.execute("UPDATE sesiones SET cerrada=1 WHERE id=?", (sesion_id,))

    def procesar_asistencias_automaticas(self, generador=None):
        momento = self.ahora().replace(tzinfo=None)
        minuto = momento.replace(second=0, microsecond=0)
        if minuto == self._ultimo_minuto_asistencia_automatica:
            return 0
        generador = generador or random
        cerradas = 0
        with self.repo.escritura() as db:
            sesiones = db.execute(
                "SELECT id FROM sesiones WHERE cerrada=0 AND fin<=?",
                (momento.isoformat(timespec="minutes"),),
            ).fetchall()
            for sesion in sesiones:
                reservas = db.execute(
                    """SELECT id FROM reservas
                       WHERE sesion_id=? AND estado='Confirmada' AND asistencia IS NULL""",
                    (sesion["id"],),
                ).fetchall()
                for reserva in reservas:
                    asistencia = int(generador.random() < 0.75)
                    db.execute(
                        "UPDATE reservas SET asistencia=? WHERE id=?",
                        (asistencia, reserva["id"]),
                    )
                db.execute(
                    "UPDATE sesiones SET cerrada=1 WHERE id=?",
                    (sesion["id"],),
                )
                cerradas += 1
        self._ultimo_minuto_asistencia_automatica = minuto
        return cerradas

    @staticmethod
    def _fecha_entrada(valor):
        momento = datetime.fromisoformat(valor)
        return momento if momento.tzinfo else momento.replace(tzinfo=ZONA)

    def aforo_actual(self, momento=None):
        momento = momento or self.ahora()
        if momento.tzinfo is None:
            momento = momento.replace(tzinfo=ZONA)
        desde = momento - timedelta(hours=4)
        filas = self.repo.consultar(
            """SELECT socio_id,fecha_hora,salida_estimada
               FROM entradas_gimnasio
               WHERE julianday(fecha_hora)>=julianday(?)""",
            (desde.isoformat(),),
        )
        dentro = set()
        for fila in filas:
            entrada = self._fecha_entrada(fila["fecha_hora"])
            salida = (
                self._fecha_entrada(fila["salida_estimada"])
                if fila["salida_estimada"]
                else entrada + timedelta(hours=2)
            )
            if entrada <= momento < salida:
                dentro.add(fila["socio_id"])
        return len(dentro)

    def entradas_por_dia(self, desde, hasta):
        inicio, fin = periodo(desde, hasta)
        return self.repo.consultar(
            """SELECT substr(fecha_hora,1,10) AS dia,
                      COUNT(DISTINCT socio_id) AS entradas
               FROM entradas_gimnasio
               WHERE substr(fecha_hora,1,10) BETWEEN ? AND ?
               GROUP BY substr(fecha_hora,1,10)
               ORDER BY dia""",
            (inicio.isoformat(), fin.isoformat()),
        )

    def establecer_prevision_aforo(self, previsiones):
        resultado = {}
        for fila in previsiones:
            dia = date.fromisoformat(fila["dia"])
            media = float(fila["media"])
            if media < 0:
                raise ValueError("La previsión de aforo no puede ser negativa.")
            resultado[dia] = media
        self._prevision_aforo = resultado

    @staticmethod
    def _poisson(media, generador):
        limite = exp(-media)
        producto = 1.0
        cantidad = 0
        while producto > limite:
            cantidad += 1
            producto *= generador.random()
        return cantidad - 1

    def procesar_entradas_simuladas(self, generador=None):
        momento = self.ahora()
        anterior = self._ultima_hora_entrada_simulada
        if anterior is None or momento <= anterior:
            self._ultima_hora_entrada_simulada = momento
            return 0

        anterior = max(anterior, momento - timedelta(days=1))
        generador = generador or random
        socios = [
            fila["id"] for fila in self.repo.consultar(
                "SELECT id FROM socios WHERE activo=1"
            )
        ]
        if not socios:
            self._ultima_hora_entrada_simulada = momento
            return 0

        inicio_dia = (
            self._fecha_entrada(anterior.isoformat())
            .astimezone(ZONA)
            .replace(hour=0, minute=0, second=0, microsecond=0)
        )
        filas = self.repo.consultar(
            """SELECT socio_id,fecha_hora,salida_estimada
               FROM entradas_gimnasio
               WHERE julianday(fecha_hora)>=julianday(?)""",
            (inicio_dia.isoformat(),),
        )
        segundos = (momento - anterior).total_seconds()
        socios_que_entraron_por_dia = {}
        for fila in filas:
            dia = self._fecha_entrada(fila["fecha_hora"]).astimezone(ZONA).date()
            socios_que_entraron_por_dia.setdefault(dia, set()).add(fila["socio_id"])

        prevision = self._prevision_aforo.get(momento.date())
        if prevision is not None and anterior.date() == momento.date():
            restantes = max(
                prevision - len(socios_que_entraron_por_dia.get(momento.date(), set())),
                0,
            )
            fin_dia = (anterior + timedelta(days=1)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            segundos_restantes = max(
                (fin_dia - anterior).total_seconds(),
                segundos,
            )
            media = restantes * segundos / segundos_restantes
        else:
            horas = segundos / 3600
            media = horas * len(socios) * 0.7 / 24
        cantidad = self._poisson(media, generador)
        llegadas = sorted(
            anterior + timedelta(seconds=generador.random() * segundos)
            for _ in range(cantidad)
        )

        nuevas = []
        for llegada in llegadas:
            dia = self._fecha_entrada(llegada.isoformat()).astimezone(ZONA).date()
            socios_que_entraron = socios_que_entraron_por_dia.setdefault(dia, set())
            ocupantes = set()
            for fila in filas:
                entrada = self._fecha_entrada(fila["fecha_hora"])
                salida = (
                    self._fecha_entrada(fila["salida_estimada"])
                    if fila["salida_estimada"]
                    else entrada + timedelta(hours=2)
                )
                if entrada <= llegada < salida:
                    ocupantes.add(fila["socio_id"])
            disponibles = [
                socio_id for socio_id in socios
                if socio_id not in socios_que_entraron and socio_id not in ocupantes
            ]
            if not disponibles:
                continue
            socio_id = generador.choice(disponibles)
            socios_que_entraron.add(socio_id)
            salida = llegada + timedelta(minutes=generador.randint(60, 210))
            entrada_texto = llegada.isoformat(timespec="seconds")
            salida_texto = salida.isoformat(timespec="seconds")
            nuevas.append(
                (
                    socio_id, entrada_texto, uuid4().hex, salida_texto,
                )
            )
            filas.append(
                {
                    "socio_id": socio_id,
                    "fecha_hora": entrada_texto,
                    "salida_estimada": salida_texto,
                }
            )

        if nuevas:
            with self.repo.escritura() as db:
                db.executemany(
                    """INSERT INTO entradas_gimnasio
                       (socio_id,fecha_hora,solicitud_id,cuota_confirmada,
                        salida_estimada,simulada)
                       VALUES (?,?,?,1,?,1)""",
                    nuevas,
                )
        self._ultima_hora_entrada_simulada = momento
        return len(nuevas)

    @staticmethod
    def _cobertura(filas, hoy):
        periodos = [
            (
                date.fromisoformat(fila["inicio_periodo"]),
                date.fromisoformat(fila["fin_periodo"]),
            )
            for fila in filas
        ]
        return calcular_cobertura_cuota(periodos, hoy)

    def estado_cuota(self, socio_id):
        filas = self.repo.consultar(
            "SELECT inicio_periodo,fin_periodo FROM cuotas WHERE socio_id=? ORDER BY inicio_periodo",
            (socio_id,),
        )
        return self._cobertura(filas, ahora().date())

    def entrada(self, socio_id, solicitud_id, confirmar=False):
        with self.repo.escritura() as db:
            if db.execute(
                "SELECT 1 FROM entradas_gimnasio WHERE solicitud_id=?", (solicitud_id,)
            ).fetchone():
                return False
            self._exigir_socio_activo(db, socio_id)
            filas = db.execute(
                "SELECT inicio_periodo,fin_periodo FROM cuotas WHERE socio_id=? ORDER BY inicio_periodo",
                (socio_id,),
            )
            estado, vigente = self._cobertura(filas, ahora().date())
            if vigente is None and not confirmar:
                raise ConfirmarCuota(estado)
            db.execute(
                """INSERT INTO entradas_gimnasio(socio_id,fecha_hora,solicitud_id,cuota_confirmada)
                   VALUES (?,?,?,?)""",
                (socio_id, instante(), solicitud_id, int(vigente is None)),
            )
        return True

    def inicio(self):
        hoy = ahora().date()
        socios = [s for s in self.socios() if s["activo"]]
        cuotas = self.repo.consultar(
            "SELECT socio_id,inicio_periodo,fin_periodo FROM cuotas ORDER BY inicio_periodo"
        )
        por_socio = {}
        for cuota in cuotas:
            por_socio.setdefault(cuota["socio_id"], []).append(cuota)
        proximas = 0
        for socio in socios:
            _, fin = self._cobertura(por_socio.get(socio["id"], []), hoy)
            if fin is not None and (fin - hoy).days <= DIAS_VENCIMIENTO:
                proximas += 1
        return (
            len(socios), len(self.entradas(hoy.isoformat(), hoy.isoformat())),
            proximas, len(self.sesiones(hoy.isoformat(), hoy.isoformat())),
        )

    def entradas(self, desde, hasta, socio_id=None):
        inicio, fin = periodo(desde, hasta)
        return self.repo.consultar(
            """SELECT e.id,e.fecha_hora,s.nombre,s.numero FROM entradas_gimnasio e
               JOIN socios s ON e.socio_id=s.id
               WHERE substr(e.fecha_hora,1,10) BETWEEN ? AND ?
                 AND (? IS NULL OR e.socio_id=?)
               ORDER BY e.fecha_hora DESC""",
            (inicio.isoformat(), fin.isoformat(), socio_id, socio_id),
        )

    def asistencias_clases(self, desde, hasta):
        inicio, fin = periodo(desde, hasta)
        return self.repo.consultar(
            """SELECT s.inicio AS fecha_hora,a.nombre AS actividad,
                      socios.numero AS numero_socio,socios.nombre AS socio,
                      CASE r.asistencia
                          WHEN 1 THEN 'Asistió'
                          WHEN 0 THEN 'No asistió'
                          ELSE 'Por marcar'
                      END AS asistencia
               FROM sesiones s
               JOIN actividades a ON a.id=s.actividad_id
               JOIN reservas r ON r.sesion_id=s.id
               JOIN socios ON socios.id=r.socio_id
               WHERE substr(s.inicio,1,10) BETWEEN ? AND ? AND s.cerrada=1
               ORDER BY s.inicio,a.nombre,socios.nombre""",
            (inicio.isoformat(), fin.isoformat()),
        )

    def visitas_por_horario(self, desde, hasta):
        dias = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
        conteo = {}
        for entrada in self.entradas(desde, hasta):
            momento = datetime.fromisoformat(entrada["fecha_hora"])
            clave = (momento.weekday(), momento.hour)
            conteo[clave] = conteo.get(clave, 0) + 1
        return [
            {"dia": dias[dia], "hora": f"{hora:02d}:00", "visitas": total}
            for (dia, hora), total in sorted(conteo.items(), key=lambda item: (-item[1], item[0]))
        ]

    def sin_visitas(self):
        limite = (ahora().date() - timedelta(days=DIAS_SIN_VISITAS)).isoformat()
        return self.repo.consultar(
            """SELECT s.id,s.nombre,s.numero,s.fecha_alta,
                      substr(MAX(e.fecha_hora),1,10) AS ultima_visita
               FROM socios s LEFT JOIN entradas_gimnasio e ON e.socio_id=s.id
               WHERE s.activo=1 GROUP BY s.id
               HAVING COALESCE(substr(MAX(e.fecha_hora),1,10),s.fecha_alta)<=?
               ORDER BY ultima_visita, s.fecha_alta""",
            (limite,),
        )

    def proximas_reservas(self, socio_id):
        return self.repo.consultar(
            """SELECT a.nombre AS actividad,s.inicio,s.sala,r.estado
               FROM reservas r JOIN sesiones s ON s.id=r.sesion_id
               JOIN actividades a ON a.id=s.actividad_id
               WHERE r.socio_id=? AND r.estado<>'Cancelada' AND s.inicio>? ORDER BY s.inicio""",
            (socio_id, ahora().replace(tzinfo=None).isoformat(timespec="minutes")),
        )

    def informe(self, desde, hasta):
        inicio, fin = periodo(desde, hasta)
        filas = self.repo.consultar(
            """SELECT a.id,a.nombre AS actividad,
                      COALESCE(SUM(s.cerrada=1 AND s.fin<=:ahora),0) AS sesiones,
                      COALESCE(SUM(CASE WHEN s.cerrada=1 AND s.fin<=:ahora THEN s.aforo ELSE 0 END),0) AS plazas,
                      COALESCE(SUM(CASE WHEN s.cerrada=1 AND s.fin<=:ahora THEN
                          (SELECT COUNT(*) FROM reservas WHERE sesion_id=s.id AND estado='Confirmada' AND asistencia=1)
                          ELSE 0 END),0) AS asistentes,
                      COALESCE(SUM((SELECT COUNT(*) FROM solicitudes_espera w
                          JOIN reservas r ON r.id=w.reserva_id WHERE r.sesion_id=s.id)),0) AS espera
               FROM actividades a LEFT JOIN sesiones s ON s.actividad_id=a.id
                  AND s.inicio>=:inicio AND s.inicio<:fin
               GROUP BY a.id ORDER BY a.nombre""",
            {
                "ahora": ahora().replace(tzinfo=None).isoformat(timespec="minutes"),
                "inicio": inicio.isoformat(),
                "fin": (fin + timedelta(days=1)).isoformat(),
            },
        )
        for fila in filas:
            ocupacion = 100 * fila["asistentes"] / fila["plazas"] if fila["plazas"] else None
            fila["porcentaje"] = ocupacion
            if fila["sesiones"] < MINIMO_SESIONES or ocupacion is None:
                fila["aviso"] = "Sin datos suficientes"
            elif ocupacion < BAJA_OCUPACION:
                fila["aviso"] = "Baja ocupación"
            elif ocupacion >= ALTA_OCUPACION:
                fila["aviso"] = "Alta ocupación"
            else:
                fila["aviso"] = "Ocupación normal"
        return filas

    def crear_mejora(self, actividad_id, descripcion, responsable, fecha):
        fecha_validada, _ = periodo(fecha, fecha)
        with self.repo.escritura() as db:
            if not db.execute("SELECT 1 FROM actividades WHERE id=?", (actividad_id,)).fetchone():
                raise ReglaGimnasio("Selecciona una actividad.")
            db.execute(
                "INSERT INTO mejoras(actividad_id,descripcion,responsable,fecha) VALUES (?,?,?,?)",
                (actividad_id, requerido(descripcion, "Descripción"),
                 requerido(responsable, "Responsable"), fecha_validada.isoformat()),
            )

    def mejoras(self):
        return self.repo.consultar(
            """SELECT m.*, a.nombre AS actividad FROM mejoras m
               JOIN actividades a ON a.id=m.actividad_id ORDER BY m.id DESC"""
        )

    def iniciar_mejora(self, mejora_id, desde, hasta):
        inicio, fin = periodo(desde, hasta)
        mejora = next((fila for fila in self.mejoras() if fila["id"] == mejora_id), None)
        if not mejora or mejora["estado"] != "Pendiente":
            raise ReglaGimnasio("Selecciona una mejora pendiente.")
        if fin > ahora().date():
            raise ReglaGimnasio("El periodo de referencia debe haber finalizado.")
        indicador = next(f for f in self.informe(desde, hasta) if f["id"] == mejora["actividad_id"])
        if indicador["sesiones"] < MINIMO_SESIONES:
            raise ReglaGimnasio(f"El periodo de referencia necesita {MINIMO_SESIONES} sesiones evaluadas.")
        with self.repo.escritura() as db:
            db.execute(
                """UPDATE mejoras SET estado='En marcha',referencia_desde=?,referencia_hasta=?,
                   ocupacion_base=?,sesiones_base=? WHERE id=? AND estado='Pendiente'""",
                (inicio.isoformat(), fin.isoformat(), indicador["porcentaje"], indicador["sesiones"], mejora_id),
            )

    def completar_mejora(self, mejora_id):
        with self.repo.escritura() as db:
            if not db.execute(
                "UPDATE mejoras SET estado='Completada' WHERE id=? AND estado='En marcha'",
                (mejora_id,),
            ).rowcount:
                raise ReglaGimnasio("Selecciona una mejora en marcha.")

    def comparar_mejora(self, mejora, desde, hasta):
        inicio, fin = periodo(desde, hasta)
        if mejora["referencia_hasta"] is None:
            raise ReglaGimnasio("Inicia la mejora para fijar su periodo de referencia.")
        anterior_desde = date.fromisoformat(mejora["referencia_desde"])
        anterior_hasta = date.fromisoformat(mejora["referencia_hasta"])
        if inicio <= anterior_hasta or fin - inicio != anterior_hasta - anterior_desde:
            raise ReglaGimnasio("El periodo debe ser posterior y tener la misma duración que el de referencia.")
        if fin > ahora().date():
            raise ReglaGimnasio("El periodo posterior debe haber finalizado.")
        resultado = next(f for f in self.informe(desde, hasta) if f["id"] == mejora["actividad_id"])
        if resultado["sesiones"] < MINIMO_SESIONES:
            raise ReglaGimnasio(f"El periodo posterior necesita {MINIMO_SESIONES} sesiones evaluadas.")
        return resultado

    def incidencias(self, solo_abiertas=True):
        return self.repo.consultar(
            "SELECT * FROM incidencias WHERE (?=0 OR estado<>'Resuelta') ORDER BY id DESC",
            (int(solo_abiertas),),
        )

    def crear_incidencia(self, equipo, ubicacion, descripcion):
        with self.repo.escritura() as db:
            db.execute(
                "INSERT INTO incidencias(equipo,ubicacion,descripcion,fecha) VALUES (?,?,?,?)",
                (requerido(equipo, "Equipo"), requerido(ubicacion, "Ubicación"),
                 requerido(descripcion, "Descripción"), instante()),
            )

    def actualizar_incidencia(self, incidencia_id, estado):
        if estado not in {"En reparación", "Resuelta"}:
            raise ReglaGimnasio("Selecciona un estado válido.")
        with self.repo.escritura() as db:
            if not db.execute(
                "UPDATE incidencias SET estado=?,fecha_resolucion=? WHERE id=? AND estado<>'Resuelta'",
                (estado, instante() if estado == "Resuelta" else None, incidencia_id),
            ).rowcount:
                raise ReglaGimnasio("Selecciona una incidencia abierta.")