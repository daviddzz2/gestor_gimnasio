import sqlite3
from datetime import date, timedelta
from urllib.parse import quote

from nicegui import run, ui

from interfaz.imagenes import subir_imagen, url_imagen
from interfaz.panel import confirmar, subtitulo
from servicios.gimnasio import ReglaGimnasio
from servicios.exportacion import (
    generar_csv_historico,
    preparar_historico_aforo,
    simular_prevision_aforo,
)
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

    hoy = gimnasio.ahora().date()
    with ui.card().classes("w-full"):
        subtitulo("Exportar histórico a CSV")
        tipo_exportacion = ui.select(
            {"aforo": "Aforo diario", "asistencias": "Asistencia a clases"},
            value="aforo",
            label="Histórico",
        ).classes("w-full max-w-sm")
        with ui.row().classes("w-full items-center"):
            desde = ui.input(
                "Desde", value=(hoy - timedelta(days=29)).isoformat()
            ).props("type=date")
            hasta = ui.input("Hasta", value=hoy.isoformat()).props("type=date")
        estado_exportacion = ui.label().classes("gym-text-muted")

        async def exportar_csv():
            boton_exportar.disable()
            estado_exportacion.set_text("Preparando CSV en segundo plano...")
            try:
                contenido = await run.io_bound(
                    generar_csv_historico,
                    gimnasio,
                    tipo_exportacion.value,
                    desde.value,
                    hasta.value,
                )
            except (sqlite3.Error, ValueError) as error:
                ui.notify(f"No se pudo generar el CSV: {error}", type="negative")
            else:
                nombre = (
                    f"historico_{tipo_exportacion.value}_"
                    f"{desde.value}_{hasta.value}.csv"
                )
                ui.download(contenido, nombre, media_type="text/csv")
                ui.notify("CSV preparado para descargar.", type="positive")
            finally:
                boton_exportar.enable()
                estado_exportacion.set_text("")

        boton_exportar = ui.button(
            "Exportar CSV", icon="download", on_click=exportar_csv
        )

    with ui.card().classes("w-full"):
        subtitulo("Previsión de aforo")
        ui.label(
            "Estimación de entradas diarias para los próximos 7 días, basada "
            "en los últimos 90 días completos y 10.000 escenarios. P10 y P90 "
            "indican el rango de resultados simulados."
        ).classes("gym-text-muted")
        filas_prevision = [None]
        estado_prevision = ui.label().classes("gym-text-muted")

        @ui.refreshable
        def mostrar_prevision():
            if filas_prevision[0] is None:
                ui.label("Calcula la previsión para ver los resultados.")
                return
            filas = [
                {
                    **fila,
                    "dia": date.fromisoformat(fila["dia"]).strftime("%d/%m/%Y"),
                }
                for fila in filas_prevision[0]
            ]
            ui.table(
                columns=[
                    {"name": "dia", "label": "Fecha", "field": "dia", "align": "left"},
                    {"name": "media", "label": "Media", "field": "media", "align": "right"},
                    {"name": "p10", "label": "P10", "field": "p10", "align": "right"},
                    {"name": "p90", "label": "P90", "field": "p90", "align": "right"},
                ],
                rows=filas,
                row_key="dia",
            ).classes("w-full")

        async def calcular_prevision():
            boton_prevision.disable()
            estado_prevision.set_text("Calculando en un proceso separado...")
            filas_prevision[0] = None
            mostrar_prevision.refresh()
            fecha_hoy = gimnasio.ahora().date()
            hasta_historico = fecha_hoy - timedelta(days=1)
            desde_historico = hasta_historico - timedelta(days=89)
            try:
                historico = await run.io_bound(
                    preparar_historico_aforo,
                    gimnasio,
                    desde_historico.isoformat(),
                    hasta_historico.isoformat(),
                )
                previsiones = await run.cpu_bound(
                    simular_prevision_aforo,
                    historico,
                    fecha_hoy.isoformat(),
                )
            except (sqlite3.Error, RuntimeError, ValueError) as error:
                ui.notify(
                    f"No se pudo calcular la previsión: {error}",
                    type="negative",
                )
            else:
                filas_prevision[0] = previsiones
                mostrar_prevision.refresh()
                ui.notify("Previsión calculada.", type="positive")
            finally:
                boton_prevision.enable()
                estado_prevision.set_text("")

        boton_prevision = ui.button(
            "Calcular previsión", icon="show_chart", on_click=calcular_prevision
        )
        mostrar_prevision()
