import sqlite3
from datetime import timedelta

from nicegui import run, ui

from servicios.bienestar import detalles_inicio
from servicios.exportacion import generar_csv_aforo_historico
from servicios.gimnasio import DIAS_VENCIMIENTO


def indicadores_recepcion(gimnasio):
    titulos = (
        "Socios activos",
        "Personas que han entrado hoy",
        f"Cuotas próximas a vencer · {DIAS_VENCIMIENTO} días",
        "Sesiones de hoy",
    )
    iconos = ("group", "login", "event", "fitness_center")
    cantidades = []

    def abrir(indice, titulo):
        filas = detalles_inicio(gimnasio)[indice]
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
                                ui.button(
                                    "Ver ficha",
                                    on_click=lambda id=socio_id: ui.navigate.to(f"/socios/{id}"),
                                ).props("outline no-caps")
            if indice == 3:
                ui.button(
                    "Abrir agenda de clases",
                    on_click=lambda: ui.navigate.to("/agenda"),
                ).props("outline no-caps")
            ui.button("Cerrar", on_click=dialogo.close).props("flat")
        dialogo.open()

    filas_por_indicador = detalles_inicio(gimnasio)
    with ui.element("section").classes("gym-rejilla"):
        for indice, (titulo, icono) in enumerate(zip(titulos, iconos)):
            filas = filas_por_indicador[indice]
            with ui.button(
                on_click=lambda i=indice, t=titulo: abrir(i, t)
            ).props("flat no-caps align=left").classes("gym-metrica-boton"):
                with ui.column().classes("items-start gap-1"):
                    ui.icon(icono, size="22px").classes("gym-text-accent")
                    cantidad = ui.label(str(len(filas))).classes(
                        "text-3xl font-bold gym-text-accent"
                    )
                    cantidades.append(cantidad)
                    ui.label(titulo).classes("font-semibold")
                    ui.label("Ver listado").classes("text-sm gym-text-muted")

    def actualizar():
        filas_por_indicador = detalles_inicio(gimnasio)
        for cantidad, filas in zip(cantidades, filas_por_indicador):
            cantidad.set_text(str(len(filas)))

    return actualizar


def panel_aforo(gimnasio, refrescar_indicadores=None):
    with ui.card().classes("w-full"):
        ui.label("Aforo actual estimado").classes("text-xl font-bold")
        aforo = ui.label().classes("text-4xl font-bold gym-text-accent")
        ui.label("Visitas activas según la salida estimada.").classes("gym-text-muted")

        def opciones_grafico():
            hasta = gimnasio.ahora().date()
            desde = hasta - timedelta(days=29)
            conteo = {
                fila["dia"]: fila["entradas"]
                for fila in gimnasio.entradas_por_dia(
                    desde.isoformat(), hasta.isoformat()
                )
            }
            dias = [desde + timedelta(days=offset) for offset in range(30)]
            return {
                "tooltip": {"trigger": "axis"},
                "grid": {"left": "3%", "right": "4%", "bottom": "12%", "containLabel": True},
                "xAxis": {
                    "type": "category",
                    "data": [dia.strftime("%d/%m") for dia in dias],
                    "axisLabel": {"rotate": 45},
                },
                "yAxis": {"type": "value", "name": "Personas"},
                "series": [{
                    "name": "Entradas",
                    "type": "bar",
                    "data": [conteo.get(dia.isoformat(), 0) for dia in dias],
                    "itemStyle": {"color": "#ff862b"},
                }],
            }

        with ui.row().classes("w-full items-center justify-between"):
            ui.label("Personas que han entrado · últimos 30 días").classes(
                "text-lg font-semibold"
            )

            async def exportar_historico():
                boton_csv.disable()
                try:
                    contenido = await run.io_bound(
                        generar_csv_aforo_historico, gimnasio
                    )
                except (sqlite3.Error, ValueError) as error:
                    ui.notify(f"No se pudo generar el CSV: {error}", type="negative")
                else:
                    ui.download(
                        contenido,
                        "aforo_historico.csv",
                        media_type="text/csv",
                    )
                    ui.notify("CSV del aforo histórico descargado.", type="positive")
                finally:
                    boton_csv.enable()

            boton_csv = ui.button(
                "Descargar CSV",
                icon="download",
                color="primary",
                on_click=exportar_historico,
            ).props("no-caps")

        grafico = ui.echart(opciones_grafico()).classes("w-full h-72")
        ultimo_minuto = [gimnasio.ahora().replace(second=0, microsecond=0)]

        def actualizar(forzar_grafico=False):
            momento = gimnasio.ahora()
            aforo.set_text(str(gimnasio.aforo_actual(momento)))
            minuto = momento.replace(second=0, microsecond=0)
            cambio_minuto = minuto != ultimo_minuto[0]
            cambio_dia = momento.date() != ultimo_minuto[0].date()
            if forzar_grafico or cambio_minuto:
                ultimo_minuto[0] = minuto
                grafico.options.update(opciones_grafico())
                grafico.update()
            if (cambio_minuto or cambio_dia) and refrescar_indicadores:
                refrescar_indicadores()

        ui.timer(1.0, actualizar)
        actualizar()

    return actualizar