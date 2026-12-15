from urllib.parse import quote

from nicegui import ui

from interfaz.imagenes import subir_imagen, url_imagen
from interfaz.panel import confirmar, subtitulo
from servicios.gimnasio import ReglaGimnasio
from servicios.proveedores import TIPOS_SOLICITUD


ICONOS = ("inventory_2", "build", "request_quote", "engineering")


def vista_equipamiento(servicio, gimnasio):
    ui.label("Equipamiento").classes("gym-titulo")

    averias_abiertas = ui.switch("Solo averías abiertas", value=True)

    @ui.refreshable
    def lista_averias():
        filas = gimnasio.incidencias(averias_abiertas.value)
        if not filas:
            ui.label("No hay averías que coincidan con el filtro.")
        for fila in filas:
            with ui.card().classes("w-full"):
                ui.label(
                    f"{fila['equipo']} · {fila['ubicacion']} · {fila['estado']}"
                ).classes("font-bold")
                ui.label(fila["descripcion"])
                ui.label(f"Comunicada el {fila['fecha'][:10]}")
                if fila["fecha_resolucion"]:
                    ui.label(f"Solucionada el {fila['fecha_resolucion'][:10]}")
                else:
                    with ui.row():
                        if fila["estado"] == "Pendiente":
                            ui.button(
                                "En reparación",
                                on_click=lambda incidencia=fila: actualizar_averia(
                                    incidencia["id"], "En reparación"
                                ),
                            ).props("outline no-caps")
                        ui.button(
                            "Marcar como solucionada",
                            on_click=lambda incidencia=fila: confirmar(
                                "¿Marcar esta avería como solucionada?",
                                lambda: actualizar_averia(
                                    incidencia["id"], "Resuelta"
                                ),
                            ),
                        ).props("outline no-caps")

    @ui.refreshable
    def historial():
        ui.label("Solicitudes registradas").classes("text-xl font-bold")
        filas = servicio.repositorio.listar_solicitudes()
        if not filas:
            ui.label("Elige arriba qué necesitas para preparar tu primera solicitud.")
        for fila in filas:
            with ui.expansion(
                f"{fila['tipo']} · {fila['asunto']} · {fila['proveedor']}",
                icon="description",
            ).classes("w-full"):
                ui.label(fila["fecha"][:10])
                ui.label(fila["descripcion"]).classes("whitespace-pre-wrap")
                cuerpo = fila["descripcion"]
                if fila["cantidad"] is not None:
                    unidades = f"Unidades solicitadas: {fila['cantidad']}"
                    ui.label(unidades)
                    cuerpo += "\n" + unidades
                if fila["incidencia_id"] is not None:
                    detalle = f"{fila['equipo']} · {fila['ubicacion']}"
                    ui.label(f"Incidencia #{fila['incidencia_id']} · {detalle} · {fila['estado_incidencia']}")
                    cuerpo += "\n" + detalle
                if fila["imagen"]:
                    ui.image(url_imagen(fila["imagen"])).classes("w-full max-w-sm rounded-lg")
                if fila["correo"]:
                    destino = quote(fila["correo"], safe="@")
                    asunto = quote(fila["asunto"])
                    borrador = f"mailto:{destino}?subject={asunto}&body={quote(cuerpo)}"
                    ui.button(
                        "Abrir borrador de correo",
                        on_click=lambda url=borrador: ui.navigate.to(url),
                    ).props("outline no-caps")
                    if fila["imagen"]:
                        ui.label("Adjunta la foto manualmente si decides enviar el correo.")
                ui.button(
                    "Eliminar solicitud",
                    icon="delete",
                    color="negative",
                    on_click=lambda solicitud_id=fila["id"]: confirmar(
                        "¿Eliminar esta solicitud de proveedor?",
                        lambda: eliminar(solicitud_id),
                    ),
                ).props("outline no-caps")

    def eliminar(solicitud_id):
        try:
            servicio.eliminar(solicitud_id)
        except ReglaGimnasio as error:
            ui.notify(str(error), type="negative")
            return
        historial.refresh()
        ui.notify("Solicitud eliminada.", type="positive")

    def actualizar_averia(incidencia_id, estado):
        try:
            gimnasio.actualizar_incidencia(incidencia_id, estado)
        except ReglaGimnasio as error:
            ui.notify(str(error), type="negative")
            return
        lista_averias.refresh()
        historial.refresh()
        ui.notify("Avería actualizada.", type="positive")

    def abrir(tipo):
        imagen_adjunta = None

        def guardar_imagen(imagen):
            nonlocal imagen_adjunta
            imagen_adjunta = imagen
            vista_imagen.set_source(url_imagen(imagen))
            vista_imagen.set_visibility(True)

        with ui.dialog() as dialogo, ui.card().classes("w-full max-w-xl"):
            ui.label(tipo).classes("text-xl font-bold")
            proveedor = ui.input("Nombre del proveedor").classes("w-full")
            correo = ui.input("Correo del proveedor (opcional)").classes("w-full")
            asunto = ui.input("Asunto").classes("w-full")
            descripcion = ui.textarea("Descripción").classes("w-full")
            cantidad = equipo = ubicacion = None
            if tipo == "Pedir equipamiento":
                cantidad = ui.number("Unidades", value=1, min=1, step=1)
            if tipo == "Comunicar avería":
                with ui.row().classes("w-full"):
                    equipo = ui.input("Máquina o equipo")
                    ubicacion = ui.input("Sala o ubicación")
                vista_imagen = ui.image().classes("w-full max-w-xs")
                vista_imagen.set_visibility(False)
                subir_imagen("Adjuntar foto de la avería", guardar_imagen)

            def guardar():
                try:
                    servicio.registrar(
                        tipo, proveedor.value, correo.value, asunto.value, descripcion.value,
                        equipo=equipo.value if equipo is not None else None,
                        ubicacion=ubicacion.value if ubicacion is not None else None,
                        cantidad=cantidad.value if cantidad is not None else None,
                        imagen=imagen_adjunta,
                    )
                except ReglaGimnasio as error:
                    ui.notify(str(error), type="negative")
                    return
                dialogo.close()
                historial.refresh()
                lista_averias.refresh()
                ui.notify("Solicitud guardada.", type="positive")

            with ui.row():
                ui.button("Cancelar", on_click=dialogo.close).props("flat")
                ui.button("Registrar solicitud", on_click=guardar)
        dialogo.open()

    averias_abiertas.on_value_change(lambda _: lista_averias.refresh())
    subtitulo("Averías")
    ui.button("Actualizar averías", icon="refresh", on_click=lista_averias.refresh)
    lista_averias()

    subtitulo("Solicitudes de equipamiento y proveedores")
    with ui.element("section").classes("gym-rejilla"):
        for tipo, icono in zip(TIPOS_SOLICITUD, ICONOS):
            ui.button(tipo, icon=icono, on_click=lambda t=tipo: abrir(t)).classes("min-h-16")
    historial()
