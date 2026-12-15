from calendar import Calendar, monthrange
from datetime import date

from nicegui import ui

from interfaz.panel import formulario_sesion, gestionar_sesion, ejecutar


MESES = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
         "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre")
DIAS = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
COLORES = {
    "gap": "#ef8b34", "pilates": "#b79bff", "body pump": "#ff7d8b",
    "body balance": "#66d9a1", "boxeo": "#ffd46b", "ciclo": "#69cfff",
}
CLASES_DEMO = (
    (("GAP", "09:30"), ("Pilates", "18:00")),
    (("Boxeo", "17:00"), ("Ciclo", "19:00")),
    (("Body Pump", "09:30"), ("Body Balance", "18:30")),
    (("Pilates", "10:00"), ("Boxeo", "18:30")),
    (("GAP", "17:30"), ("Body Pump", "19:00")),
    (("Ciclo", "10:00"), ("Body Balance", "11:30")),
    (("Pilates", "11:00"),),
)
ESTILOS = """
<style>
.gym-cal-scroll {width:100%; overflow-x:auto}
.gym-cal-grid {display:grid; grid-template-columns:repeat(7,minmax(120px,1fr));
               gap:6px; min-width:850px; padding:2px; width:100%}
.gym-cal-dia {min-height:110px; background:#1b1c20; border:1px solid #34353c;
              border-radius:10px; text-align:left; justify-content:start; align-content:start;
              cursor:pointer; padding:10px; gap:5px}
.gym-cal-dia:hover,.gym-cal-dia:focus-visible {border-color:#ff862b; outline:1px solid #ff862b}
.gym-cal-dia.hoy {border-color:#ff862b}
.gym-cal-fuera {min-height:110px; background:#151619; border-radius:10px}
.gym-cal-etiqueta {border-left:3px solid var(--clase); background:#263038; color:var(--clase);
                   padding:2px 6px; border-radius:4px; max-width:100%; overflow:hidden;
                   text-overflow:ellipsis; white-space:nowrap; font-size:12px}
.gym-cal-cabecera {color:#d0d1d6; padding:8px; font-size:14px; font-weight:700}
</style>
"""


def color_clase(nombre):
    clave = nombre.casefold()
    alternativa = tuple(COLORES.values())
    return COLORES.get(clave, alternativa[sum(map(ord, clave)) % len(alternativa)])


def vista_calendario(gimnasio):
    ui.add_head_html(ESTILOS)
    hoy_inicial = gimnasio.ahora().date()
    celdas = {}
    ultimo_dia = [hoy_inicial]
    ui.label("Agenda de clases").classes("gym-titulo")
    with ui.row().classes("items-center"):
        mes = ui.select(
            {i: nombre for i, nombre in enumerate(MESES, 1)},
            value=hoy_inicial.month, label="Mes",
        ).classes("min-w-40")
        anio = ui.number(
            "Año", value=hoy_inicial.year, min=1900, max=9998, step=1
        ).classes("w-28")
        actividad = ui.input("Nueva actividad")
        ui.button("Crear actividad", on_click=lambda: ejecutar(
            lambda: gimnasio.crear_actividad(actividad.value),
            lambda: actividad.set_value(""),
        ))
        ui.button("Nueva sesión", icon="add", on_click=lambda: formulario_sesion(
            gimnasio, calendario.refresh
        ))

        def ir_al_mes_actual():
            momento = gimnasio.ahora()
            mes.set_value(momento.month)
            anio.set_value(momento.year)
            calendario.refresh()

        ui.button("Mes actual", on_click=ir_al_mes_actual).props("outline")

    def abrir_dia(dia, clases):
        with ui.dialog() as dialogo, ui.card().classes("w-full max-w-xl"):
            ui.label(f"{DIAS[dia.weekday()]} {dia.day} de {MESES[dia.month - 1]}").classes(
                "text-xl font-bold"
            )
            if not clases:
                ui.label("No hay clases programadas para este día.")
            for clase in clases:
                with ui.row().classes("w-full items-center justify-between"):
                    with ui.column().classes("gap-1"):
                        ui.label(clase["actividad"]).classes("font-bold").style(
                            f"color:{color_clase(clase['actividad'])}"
                        )
                        ui.label(f"{clase['inicio'][11:16]}–{clase['fin'][11:16]}")
                        if clase.get("id") is not None:
                            ui.label(
                                f"{clase['entrenador']} · {clase['sala']} · "
                                f"{clase['ocupadas']}/{clase['aforo']} plazas ocupadas"
                            )
                            ui.label(gimnasio.estado_sesion(clase)).classes("text-grey-4")
                    if clase.get("id") is not None:
                        with ui.row():
                            ui.button("Editar", on_click=lambda c=clase: formulario_sesion(
                                gimnasio, calendario.refresh, c
                            )).props("outline")
                            ui.button("Reservas", on_click=lambda c=clase: gestionar_sesion(
                                gimnasio, c, calendario.refresh
                            ))
            ui.button("Cerrar", on_click=dialogo.close).props("flat")
        dialogo.open()

    @ui.refreshable
    def calendario():
        celdas.clear()
        if anio.value is None or not 1900 <= anio.value <= 9998 or int(anio.value) != anio.value:
            ui.label("Introduce un año válido.")
            return
        hoy = gimnasio.ahora().date()
        primero = date(int(anio.value), mes.value, 1)
        ultimo = primero.replace(day=monthrange(primero.year, primero.month)[1])
        sesiones = gimnasio.sesiones(primero.isoformat(), ultimo.isoformat())
        por_dia = {}
        for sesion in sesiones:
            por_dia.setdefault(sesion["inicio"][:10], []).append(sesion)
        semana_calendario = Calendar(firstweekday=0).monthdatescalendar(primero.year, primero.month)
        demo = not sesiones
        if demo:
            ui.label(
                "Horario de ejemplo. Cuando programes una sesión en este mes, "
                "el calendario mostrará las clases reales."
            ).classes("text-grey-4")
        with ui.row().classes("gap-3"):
            for nombre in ("GAP", "Pilates", "Body Pump", "Body Balance", "Boxeo", "Ciclo"):
                ui.label(nombre).classes("gym-cal-etiqueta").style(
                    f"--clase:{color_clase(nombre)}"
                )
        with ui.element("div").classes("gym-cal-scroll"):
            with ui.element("div").classes("gym-cal-grid"):
                for nombre in DIAS:
                    ui.label(nombre).classes("gym-cal-cabecera")
                for semana in semana_calendario:
                    for dia in semana:
                        if dia.month != primero.month:
                            ui.element("div").classes("gym-cal-fuera")
                            continue
                        clases = por_dia.get(dia.isoformat(), [])
                        if demo:
                            clases = [
                                {"actividad": nombre, "inicio": f"{dia}T{hora}",
                                 "fin": f"{dia}T{int(hora[:2])+1:02d}:{hora[3:]}"}
                                for nombre, hora in CLASES_DEMO[dia.weekday()]
                            ]
                        celda = ui.element("button").props("type=button").classes(
                            "gym-cal-dia flex flex-col" + (" hoy" if dia == hoy else "")
                        ).on("click", lambda d=dia, c=clases: abrir_dia(d, c))
                        celdas[dia] = celda
                        with celda:
                            ui.label(str(dia.day)).classes("font-bold")
                            for clase in clases[:2]:
                                ui.label(
                                    f"{clase['inicio'][11:16]} · {clase['actividad']}"
                                ).classes("gym-cal-etiqueta").style(
                                    f"--clase:{color_clase(clase['actividad'])}"
                                )
                            if len(clases) > 2:
                                ui.label(f"+{len(clases)-2} más").classes("text-xs")

    mes.on_value_change(lambda _: calendario.refresh())
    anio.on_value_change(lambda _: calendario.refresh())

    def actualizar_dia_actual():
        dia_actual = gimnasio.ahora().date()
        if dia_actual == ultimo_dia[0]:
            return
        anterior = celdas.get(ultimo_dia[0])
        if anterior is not None:
            anterior.classes(remove="hoy")
        actual = celdas.get(dia_actual)
        if actual is not None:
            actual.classes(add="hoy")
        ultimo_dia[0] = dia_actual

    ui.timer(1.0, actualizar_dia_actual)
    calendario()
