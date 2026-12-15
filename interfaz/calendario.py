from calendar import Calendar, monthrange
from datetime import date

from nicegui import ui

from interfaz.panel import formulario_sesion, gestionar_sesion, ejecutar


MESES = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
         "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre")
DIAS = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
COLORES = {
    "gap": ("#ef8b34", "#91450c", "#fff1e2"),
    "pilates": ("#b79bff", "#6842a8", "#f3edff"),
    "body pump": ("#ff7d8b", "#aa3b4d", "#fff0f2"),
    "body balance": ("#66d9a1", "#1a7545", "#eaf8ef"),
    "boxeo": ("#ffd46b", "#765400", "#fff7df"),
    "ciclo": ("#69cfff", "#09668b", "#e8f7ff"),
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
.gym-cal-scroll {width:100%; min-width:0}
.gym-cal-grid {display:grid; grid-template-columns:repeat(7,minmax(0,1fr));
               gap:6px; min-width:0; padding:2px; width:100%}
.gym-cal-dia {min-width:0; min-height:110px; background:var(--gym-calendar-bg); border:1px solid #34353c;
              border-radius:10px; text-align:left; justify-content:start; align-content:start;
              cursor:pointer; padding:10px; gap:5px; overflow:hidden}
.gym-cal-dia:hover,.gym-cal-dia:focus-visible {border-color:var(--gym-accent); outline:1px solid var(--gym-accent)}
.gym-cal-dia.hoy {border-color:var(--gym-accent)}
.gym-cal-fecha,.gym-cal-clases {min-width:0;width:100%}
.gym-cal-dia-semana,.gym-cal-sin-clases {display:none}
.gym-cal-fuera {min-height:110px; background:var(--gym-calendar-outside); border-radius:10px}
.gym-cal-etiqueta {border-left:3px solid var(--clase-oscuro); background:var(--gym-calendar-tag); color:var(--clase-oscuro);
                   padding:2px 6px; border-radius:4px; max-width:100%; overflow:hidden;
                   text-overflow:ellipsis; white-space:nowrap; font-size:12px}
.gym-cal-actividad {color:var(--clase-oscuro)}
.gym-cal-cabecera {color:var(--gym-text-muted); padding:8px; font-size:14px; font-weight:700}
body:not(.body--dark) .gym-cal-dia {border-color:#d5d9df}
body:not(.body--dark) .gym-cal-dia:hover,
body:not(.body--dark) .gym-cal-dia:focus-visible,
body:not(.body--dark) .gym-cal-dia.hoy {border-color:var(--gym-accent)}
body:not(.body--dark) .gym-cal-etiqueta {
  border-left-color:var(--clase-claro);background:var(--clase-fondo);color:var(--clase-claro)
}
body:not(.body--dark) .gym-cal-actividad {color:var(--clase-claro)}
body[data-gym-vista=movil] .gym-cal-scroll {overflow:visible}
body[data-gym-vista=movil] .gym-cal-grid {grid-template-columns:minmax(0,1fr);gap:8px}
body[data-gym-vista=movil] .gym-cal-cabecera,
body[data-gym-vista=movil] .gym-cal-fuera {display:none}
body[data-gym-vista=movil] .gym-cal-dia {
  display:grid!important;grid-template-columns:76px minmax(0,1fr);align-items:start;
  min-height:0;padding:10px;gap:12px
}
body[data-gym-vista=movil] .gym-cal-fecha {width:auto;align-items:flex-start}
body[data-gym-vista=movil] .gym-cal-dia-semana,
body[data-gym-vista=movil] .gym-cal-sin-clases {display:block}
body[data-gym-vista=movil] .gym-cal-clases {align-items:stretch}
body[data-gym-vista=movil] .gym-cal-etiqueta {white-space:normal;overflow-wrap:anywhere}
@media (max-width:640px) {
  .gym-cal-scroll {overflow:visible}
  .gym-cal-grid {grid-template-columns:minmax(0,1fr);gap:8px}
  .gym-cal-cabecera,.gym-cal-fuera {display:none}
  .gym-cal-dia {
    display:grid!important;grid-template-columns:76px minmax(0,1fr);align-items:start;
    min-height:0;padding:10px;gap:12px
  }
  .gym-cal-fecha {width:auto;align-items:flex-start}
  .gym-cal-dia-semana,.gym-cal-sin-clases {display:block}
  .gym-cal-clases {align-items:stretch}
  .gym-cal-etiqueta {white-space:normal;overflow-wrap:anywhere}
}
</style>
"""


def estilo_clase(nombre):
    clave = nombre.casefold()
    alternativa = tuple(COLORES.values())
    oscuro, claro, fondo = COLORES.get(
        clave, alternativa[sum(map(ord, clave)) % len(alternativa)]
    )
    return (
        f"--clase-oscuro:{oscuro};--clase-claro:{claro};--clase-fondo:{fondo}"
    )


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
                        ui.label(clase["actividad"]).classes(
                            "font-bold gym-cal-actividad"
                        ).style(estilo_clase(clase["actividad"]))
                        ui.label(f"{clase['inicio'][11:16]}–{clase['fin'][11:16]}")
                        if clase.get("id") is not None:
                            ui.label(
                                f"{clase['entrenador']} · {clase['sala']} · "
                                f"{clase['ocupadas']}/{clase['aforo']} plazas ocupadas"
                            )
                            ui.label(gimnasio.estado_sesion(clase)).classes("gym-text-muted")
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
            ).classes("gym-text-muted")
        with ui.row().classes("gap-3"):
            for nombre in ("GAP", "Pilates", "Body Pump", "Body Balance", "Boxeo", "Ciclo"):
                ui.label(nombre).classes("gym-cal-etiqueta").style(
                    estilo_clase(nombre)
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
                            with ui.column().classes("gym-cal-fecha"):
                                ui.label(str(dia.day)).classes("font-bold")
                                ui.label(DIAS[dia.weekday()]).classes("gym-cal-dia-semana")
                            with ui.column().classes("gym-cal-clases"):
                                if not clases:
                                    ui.label("Sin clases").classes("gym-cal-sin-clases gym-text-muted")
                                for clase in clases[:2]:
                                    ui.label(
                                        f"{clase['inicio'][11:16]} · {clase['actividad']}"
                                    ).classes("gym-cal-etiqueta").style(
                                        estilo_clase(clase["actividad"])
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
