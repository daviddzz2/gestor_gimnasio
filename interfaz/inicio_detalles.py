from nicegui import ui

from servicios.bienestar import detalles_inicio
from servicios.gimnasio import DIAS_VENCIMIENTO


def indicadores_recepcion(gimnasio):
    activos, entradas, cuotas, sesiones = detalles_inicio(gimnasio)
    grupos = (
        ("Socios activos", "group", activos),
        ("Entradas de hoy", "login", entradas),
        (f"Cuotas próximas a vencer · {DIAS_VENCIMIENTO} días", "event", cuotas),
        ("Sesiones de hoy", "fitness_center", sesiones),
    )

    def abrir(indice, titulo, filas):
        with ui.dialog() as dialogo, ui.card().classes("w-full max-w-xl"):
            ui.label(titulo).classes("text-xl font-bold")
            if not filas:
                ui.label("Todavía no hay registros para este indicador.")
            with ui.scroll_area().classes("w-full").style(
                f"height:{min(300, max(35, len(filas) * 55))}px"
            ):
                for fila in filas:
                    with ui.row().classes("w-full items-center justify-between"):
                        if indice == 3:
                            ui.label(
                                f"{fila['inicio'][11:16]} · {fila['actividad']} · {fila['sala']}"
                            )
                        else:
                            detalle = fila.get("vence") or fila.get("fecha_hora", "")[11:16]
                            sufijo = f" · {detalle}" if detalle else ""
                            ui.label(f"{fila['numero']} · {fila['nombre']}{sufijo}")
                            socio_id = fila.get("socio_id") if indice == 1 else fila["id"]
                            if socio_id is not None:
                                ui.link("Ver ficha", f"/socios/{socio_id}").classes("text-orange-4")
            if indice == 3:
                ui.link("Abrir agenda de clases", "/agenda").classes("text-orange-4")
            ui.button("Cerrar", on_click=dialogo.close).props("flat")
        dialogo.open()

    with ui.element("section").classes("gym-rejilla"):
        for indice, (titulo, icono, filas) in enumerate(grupos):
            with ui.button(
                on_click=lambda i=indice, t=titulo, f=filas: abrir(i, t, f)
            ).props("flat no-caps align=left").classes("gym-metrica-boton"):
                with ui.column().classes("items-start gap-1"):
                    ui.icon(icono, size="22px").classes("text-orange-4")
                    ui.label(str(len(filas))).classes("text-3xl font-bold text-orange-4")
                    ui.label(titulo).classes("font-semibold")
                    ui.label("Ver listado").classes("text-sm text-grey-4")