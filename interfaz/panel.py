from nicegui import ui

from servicios.socios_cuotas import ServicioSociosCuotas


def mostrar_inicio(servicio: ServicioSociosCuotas) -> None:
    socios = servicio.listar_socios()
    socios_activos = sum(socio.activo for socio in socios)
    avisos = servicio.listar_avisos_cuotas()

    with ui.column().classes("gym-portada"):
        ui.label("Panel de recepción").classes("gym-titulo")
        ui.label(
            "Gestiona las fichas de los socios, registra pagos y revisa "
            "las cuotas que requieren atención."
        ).classes("gym-subtitulo")

        with ui.row().classes("items-center gap-3"):
            ui.link("Gestionar socios", "/socios").classes(
                "gym-accion gym-accion-principal"
            )
            ui.link("Revisar avisos", "/avisos").classes("gym-accion")

    indicadores = (
        ("group", "Socios registrados", len(socios)),
        ("how_to_reg", "Socios activos", socios_activos),
        ("notifications_active", "Avisos de cuota", len(avisos)),
    )

    with ui.element("section").classes("gym-rejilla"):
        for icono, etiqueta, valor in indicadores:
            with ui.card().classes("gym-metrica"):
                ui.icon(icono, size="25px")
                ui.label(str(valor)).classes("gym-metrica-valor")
                ui.label(etiqueta).classes("gym-metrica-etiqueta")


def mostrar_avisos(servicio: ServicioSociosCuotas) -> None:
    def actualizar_avisos() -> None:
        avisos = servicio.listar_avisos_cuotas()
        tabla.rows = avisos
        tabla.set_visibility(bool(avisos))
        mensaje_vacio.set_visibility(not avisos)

    ui.label("Avisos de cuota").classes("gym-titulo")
    ui.label(
        "Socios activos cuya cuota no cubre el día de hoy."
    ).classes("gym-subtitulo")

    with ui.row().classes("items-center gap-3"):
        ui.button(
            "Actualizar avisos",
            icon="refresh",
            on_click=actualizar_avisos,
        )
        ui.link("Ir a socios y cuotas", "/socios").classes("gym-accion")

    mensaje_vacio = ui.label(
        "No hay cuotas que requieran atención."
    ).classes("gym-subtitulo")

    tabla = ui.table(
        columns=[
            {
                "name": "numero",
                "label": "N.º de socio",
                "field": "numero",
                "align": "left",
            },
            {
                "name": "nombre",
                "label": "Socio",
                "field": "nombre",
                "align": "left",
            },
            {
                "name": "motivo",
                "label": "Motivo del aviso",
                "field": "motivo",
                "align": "left",
            },
        ],
        rows=[],
        row_key="numero",
        pagination=10,
    ).classes("w-full")

    actualizar_avisos()