from contextlib import closing
from datetime import date, datetime, time, timedelta

from datos.ejemplos_presentacion import ENTRENADORES_EJEMPLO, SOCIOS_EJEMPLO
from persistencia.archivos import RepositorioArchivos
from persistencia.base_datos import conectar, inicializar_base_datos
from persistencia.operaciones import Operaciones


def _dia(hoy: date, desplazamiento: int) -> str:
    return (hoy + timedelta(days=desplazamiento)).isoformat()


def _momento(hoy: date, desplazamiento: int, hora: int, minuto: int = 0) -> str:
    dia = hoy + timedelta(days=desplazamiento)
    return datetime.combine(dia, time(hora, minuto)).isoformat(timespec="minutes")


def cargar_datos_presentacion(db, hoy: date | None = None) -> int:
    """Reemplaza socios y entrenadores con un conjunto demostrativo relacionado."""
    hoy = hoy or date.today()

    with db:
        db.execute("BEGIN IMMEDIATE")
        for tabla in (
            "movimientos_reserva",
            "solicitudes_espera",
            "reservas",
            "sesiones",
            "dietas_semanales",
            "rutinas",
            "planes_personales",
            "perfiles_profesores",
            "entradas_gimnasio",
            "fotos_socios",
            "cuotas",
            "entrenadores",
            "socios",
        ):
            db.execute(f"DELETE FROM {tabla}")

        socios = {}
        for indice, (numero, nombre, contacto, activo) in enumerate(SOCIOS_EJEMPLO, 1):
            socio_id = db.execute(
                """INSERT INTO socios(numero,nombre,contacto,fecha_alta,activo)
                   VALUES (?,?,?,?,?)""",
                (numero, nombre, contacto, _dia(hoy, -90 + indice), int(activo)),
            ).lastrowid
            socios[numero] = socio_id

        periodos_cuota = {
            "1001": ((-60, -31), (-30, 20)),
            "1002": ((-30, 29),),
            "1003": ((-30, 4), (5, 35)),
            "1004": ((-30, 29),),
            "1005": ((-10, 4),),
            "1006": ((-5, 25),),
            "1007": ((-60, -31), (-30, 30)),
            "1008": ((-15, 15),),
        }
        cuotas_insertadas = 0
        for numero, _, _, activo in SOCIOS_EJEMPLO:
            periodos = periodos_cuota.get(
                numero,
                ((-30, 29),) if activo else ((-60, -31), (-30, -1)),
            )
            for inicio, fin in periodos:
                db.execute(
                    """INSERT INTO cuotas(
                           socio_id,importe_centimos,fecha_pago,inicio_periodo,fin_periodo
                       ) VALUES (?,?,?,?,?)""",
                    (
                        socios[numero],
                        3990,
                        _dia(hoy, inicio),
                        _dia(hoy, inicio),
                        _dia(hoy, fin),
                    ),
                )
                cuotas_insertadas += 1

        entrenadores = {}
        for entrenador in ENTRENADORES_EJEMPLO:
            entrenador_id = db.execute(
                "INSERT INTO entrenadores(nombre,especialidad) VALUES (?,?)",
                (entrenador["nombre"], entrenador["especialidad"]),
            ).lastrowid
            entrenadores[entrenador["nombre"]] = entrenador_id
            db.execute(
                "INSERT INTO perfiles_profesores VALUES (?,?,?,?)",
                (
                    entrenador_id,
                    entrenador["contacto"],
                    entrenador["clases"],
                    entrenador["horario"],
                ),
            )
            for nombre, horario, descripcion in entrenador["planes"]:
                db.execute(
                    """INSERT INTO planes_personales(
                           entrenador_id,nombre,horario,descripcion
                       ) VALUES (?,?,?,?)""",
                    (entrenador_id, nombre, horario, descripcion),
                )

        rutinas = (
            ("1001", "Fuerza general", "Sentadilla · 3×10; remo · 3×12; plancha · 3×20 s", 0),
            ("1005", "Mejorar resistencia", "Bicicleta · 15 min; circuito funcional · 3 vueltas", 1),
            ("1006", "Movilidad y postura", "Movilidad de cadera · 3×10; puente de glúteo · 3×12", 2),
            ("1008", "Iniciación al boxeo", "Técnica de sombra · 4×2 min; movilidad · 10 min", 3),
        )
        nombres_entrenadores = tuple(entrenadores)
        for numero, objetivo, ejercicios, indice_entrenador in rutinas:
            db.execute(
                """INSERT INTO rutinas(socio_id,entrenador_id,objetivo,ejercicios)
                   VALUES (?,?,?,?)""",
                (
                    socios[numero],
                    entrenadores[nombres_entrenadores[indice_entrenador]],
                    objetivo,
                    ejercicios,
                ),
            )

        actividades = {}
        for nombre in ("Yoga", "Pilates", "Ciclo indoor", "Fuerza funcional", "Boxeo"):
            db.execute("INSERT OR IGNORE INTO actividades(nombre) VALUES (?)", (nombre,))
            actividad_id = db.execute(
                "SELECT id FROM actividades WHERE nombre=? COLLATE NOCASE", (nombre,)
            ).fetchone()[0]
            actividades[nombre] = actividad_id

        especificaciones_sesion = (
            (-2, "Yoga", 0, 18, "Sala A", 8, 1),
            (0, "Boxeo", 3, 9, "Sala B", 6, 0),
            (2, "Pilates", 2, 18, "Sala C", 2, 0),
            (3, "Ciclo indoor", 1, 7, "Sala A", 8, 0),
            (5, "Fuerza funcional", 4, 10, "Sala B", 6, 0),
        )
        sesiones = []
        for (
            desplazamiento,
            actividad,
            indice_entrenador,
            hora,
            sala,
            aforo,
            cerrada,
        ) in especificaciones_sesion:
            inicio = _momento(hoy, desplazamiento, hora)
            fin = _momento(hoy, desplazamiento, hora + 1)
            sesion_id = db.execute(
                """INSERT INTO sesiones(
                       actividad_id,entrenador_id,inicio,fin,sala,aforo,cerrada
                   ) VALUES (?,?,?,?,?,?,?)""",
                (
                    actividades[actividad],
                    entrenadores[nombres_entrenadores[indice_entrenador]],
                    inicio,
                    fin,
                    sala,
                    aforo,
                    cerrada,
                ),
            ).lastrowid
            sesiones.append(sesion_id)

        reservas_demo = (
            (0, "1005", "Confirmada", True, -3),
            (0, "1006", "Confirmada", False, -3),
            (0, "1007", "Confirmada", True, -3),
            (1, "1005", "Confirmada", None, 0),
            (1, "1006", "Confirmada", None, 0),
            (2, "1001", "Confirmada", None, 0),
            (2, "1005", "Confirmada", None, 0),
            (2, "1008", "En espera", None, 0),
            (3, "1003", "Confirmada", None, 0),
            (3, "1006", "Confirmada", None, 0),
            (3, "1007", "Confirmada", None, 0),
            (4, "1008", "Confirmada", None, 0),
            (4, "1001", "Cancelada", None, -1),
        )
        for indice, (
            sesion_indice,
            numero,
            estado,
            asistio,
            dias_solicitud,
        ) in enumerate(reservas_demo, 1):
            solicitada = _momento(hoy, dias_solicitud, 12, indice)
            cancelada = _momento(hoy, 1, 9) if estado == "Cancelada" else None
            reserva_id = db.execute(
                """INSERT INTO reservas(
                       sesion_id,socio_id,estado,asistencia,solicitada,cancelada
                   ) VALUES (?,?,?,?,?,?)""",
                (
                    sesiones[sesion_indice],
                    socios[numero],
                    estado,
                    None if asistio is None else int(asistio),
                    solicitada,
                    cancelada,
                ),
            ).lastrowid
            if estado == "En espera":
                db.execute(
                    "INSERT INTO solicitudes_espera(reserva_id,fecha) VALUES (?,?)",
                    (reserva_id, solicitada),
                )
            elif estado == "Cancelada":
                db.execute(
                    "INSERT INTO movimientos_reserva(reserva_id,accion,fecha) VALUES (?,?,?)",
                    (reserva_id, "Cancelada", cancelada),
                )

        entradas = (
            ("1001", -40, 9, 15, False),
            ("1002", -5, 18, 30, True),
            ("1005", -1, 8, 45, False),
            ("1006", -1, 12, 10, False),
            ("1007", -3, 17, 20, False),
            ("1008", -1, 19, 5, False),
            ("1005", 0, 8, 50, False),
            ("1008", 0, 10, 5, False),
        )
        for indice, (numero, dias, hora, minuto, cuota_confirmada) in enumerate(entradas, 1):
            db.execute(
                """INSERT INTO entradas_gimnasio(
                       socio_id,fecha_hora,solicitud_id,cuota_confirmada
                   ) VALUES (?,?,?,?)""",
                (
                    socios[numero],
                    _momento(hoy, dias, hora, minuto),
                    f"presentacion-{hoy.isoformat()}-{indice}",
                    int(cuota_confirmada),
                ),
            )

    return cuotas_insertadas


def asegurar_cuotas_iniciales(operaciones: Operaciones, hoy: date | None = None) -> int:
    """Crea un historial de cuotas de demostración si todavía no existe ninguno."""
    hoy = hoy or date.today()
    with operaciones.escritura() as db:
        if db.execute("SELECT 1 FROM cuotas LIMIT 1").fetchone():
            return 0

        socios = db.execute(
            "SELECT id FROM socios WHERE activo=1 ORDER BY id"
        ).fetchall()
        cuotas_insertadas = 0
        for indice, socio in enumerate(socios):
            importe = 2990 if indice % 3 == 0 else 3990
            for desplazamiento in (-60, -30, 0):
                inicio = hoy + timedelta(days=desplazamiento)
                fin = inicio + timedelta(days=29)
                db.execute(
                    """INSERT INTO cuotas(
                           socio_id,importe_centimos,fecha_pago,inicio_periodo,fin_periodo
                       ) VALUES (?,?,?,?,?)""",
                    (
                        socio["id"],
                        importe,
                        inicio.isoformat(),
                        inicio.isoformat(),
                        fin.isoformat(),
                    ),
                )
                cuotas_insertadas += 1
        return cuotas_insertadas


def main() -> None:
    from servicios.bienestar import CatalogoEntrenamiento

    inicializar_base_datos()
    operaciones = Operaciones()
    operaciones.inicializar()
    RepositorioArchivos(operaciones).inicializar()
    CatalogoEntrenamiento(operaciones).inicializar()
    with closing(conectar()) as db:
        cuotas = cargar_datos_presentacion(db)
    print(
        f"Datos de presentación cargados: {len(SOCIOS_EJEMPLO)} socios, "
        f"{sum(socio[3] for socio in SOCIOS_EJEMPLO)} activos, "
        f"{cuotas} cuotas y 5 entrenadores."
    )


if __name__ == "__main__":
    main()
