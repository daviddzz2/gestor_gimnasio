from datetime import datetime
import random

from nicegui import ui

from servicios.gimnasio import ahora


EQUIPOS = (
    ("Cinta 1", "directions_run"), ("Cinta 2", "directions_run"),
    ("Bici 1", "directions_bike"), ("Remo", "rowing"),
    ("Prensa", "fitness_center"), ("Polea", "fitness_center"),
    ("Banco", "fitness_center"), ("Rack", "fitness_center"),
)
SALAS = ("Sala ciclo", "Sala polivalente", "Sala boxeo")
ESTILO = """
<style>
.gym-plano {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));
            gap:12px;width:100%;padding:14px;border:2px solid #494349;border-radius:20px;
            background:#151518}
.gym-zona {padding:14px;background:#1f2025;border:1px solid #393941;border-radius:12px;gap:12px}
.gym-equipos {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;width:100%}
.gym-equipo.q-btn {background:#292c32;color:#fff;min-height:72px;width:100%}
.gym-equipo .q-btn__content {gap:6px; flex-wrap:wrap}
.gym-mapa-entrada {min-height:70px;border:1px dashed #7b643f;width:100%;border-radius:8px;
                   align-items:center;justify-content:center}
</style>
"""


def vista_mapa(gimnasio):
    ui.add_head_html(ESTILO)
    ui.label("Mapa del gimnasio").classes("gym-titulo")
    ui.label(
        "Ocupación: máquinas simuladas cada 5 segundos. Las salas consultan la agenda real."
    )
    with ui.row().classes("items-center"):
        ui.icon("circle", color="positive", size="14px")
        ui.label("Libre")
        ui.icon("circle", color="negative", size="14px")
        ui.label("Ocupado")
        estado_actualizacion = ui.label().classes("gym-text-muted")

    elegidos = {}
    salas_activas = {}

    def detalle(nombre, es_sala):
        datos = salas_activas.get(nombre) if es_sala else elegidos.get(nombre)
        with ui.dialog() as dialogo, ui.card():
            ui.label(nombre).classes("text-xl font-bold")
            ui.label("Ocupado" if datos else "Libre")
            if es_sala and datos:
                for sesion in datos:
                    ui.label(
                        f"{sesion['actividad']} · {sesion['inicio'][11:16]}–{sesion['fin'][11:16]}"
                    )
            if es_sala:
                ui.button(
                    "Abrir agenda de clases",
                    on_click=lambda: ui.navigate.to("/agenda"),
                ).props("outline no-caps")
            ui.button("Cerrar", on_click=dialogo.close).props("flat")
        dialogo.open()

    def equipo(nombre, icono, es_sala=False):
        ocupado = bool(salas_activas.get(nombre) if es_sala else elegidos.get(nombre))
        with ui.button(
            on_click=lambda: detalle(nombre, es_sala)
        ).props("no-caps unelevated").classes("gym-equipo"):
            ui.icon("circle", color="negative" if ocupado else "positive", size="12px")
            ui.icon(icono, size="17px")
            ui.label(nombre)
            ui.label("Ocupado" if ocupado else "Libre").classes("text-xs")

    @ui.refreshable
    def plano():
        with ui.element("section").classes("gym-plano"):
            for nombre, grupo in (("Zona cardio", EQUIPOS[:4]), ("Zona de fuerza", EQUIPOS[4:])):
                with ui.column().classes("gym-zona w-full"):
                    ui.label(nombre).classes("text-lg font-bold")
                    with ui.element("div").classes("gym-equipos"):
                        for maquina, icono in grupo:
                            equipo(maquina, icono)
            with ui.column().classes("gym-zona w-full"):
                ui.label("Salas de clases").classes("text-lg font-bold")
                for sala in salas_activas:
                    equipo(sala, "meeting_room", True)
                ui.label("Entrada / recepción").classes("gym-mapa-entrada flex")

    def actualizar(refrescar=True):
        momento = ahora()
        local = momento.replace(tzinfo=None)
        dia = momento.date().isoformat()
        nuevas_salas = {sala: [] for sala in SALAS}
        for sesion in gimnasio.sesiones(dia, dia):
            nombre = next(
                (sala for sala in nuevas_salas if sala.casefold() == sesion["sala"].casefold()),
                sesion["sala"],
            )
            nuevas_salas.setdefault(nombre, [])
            if (not sesion["cerrada"]
                    and datetime.fromisoformat(sesion["inicio"]) <= local
                    < datetime.fromisoformat(sesion["fin"])):
                nuevas_salas[nombre].append(sesion)
        nuevas_maquinas = {nombre: random.random() < .43 for nombre, _ in EQUIPOS}
        if nuevas_maquinas == elegidos:
            primera = EQUIPOS[0][0]
            nuevas_maquinas[primera] = not nuevas_maquinas[primera]
        elegidos.update(nuevas_maquinas)
        salas_activas.clear()
        salas_activas.update(nuevas_salas)
        estado_actualizacion.set_text(momento.strftime("Actualizado a las %H:%M:%S"))
        if refrescar:
            plano.refresh()

    actualizar(refrescar=False)
    plano()
    ui.timer(5.0, actualizar, immediate=False)