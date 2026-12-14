from uuid import uuid4

from nicegui import ui

from excepciones import SocioNoEncontrado
from servicios.recepcion import (
    DIAS_AVISO_VENCIMIENTO,
    ConfirmacionCuotaRequerida,
    ServicioRecepcion,
    SocioInactivo,
)
from servicios.socios_cuotas import ServicioSociosCuotas


def mostrar_inicio(recepcion: ServicioRecepcion) -> None:
    with ui.column().classes("gym-portada"):
        ui.label("Recepción").classes("gym-titulo")
        ui.label("Busca un socio, comprueba su cuota y registra su entrada.").classes(
            "gym-subtitulo"
        )
        ui.link("Gestionar socios", "/socios").classes(
            "gym-accion gym-accion-principal"
        )

    etiquetas = (
        ("group", "Socios activos"),
        ("login", "Entradas de hoy"),
        (
            "event",
            f"Cuotas que vencen en {DIAS_AVISO_VENCIMIENTO} días o menos",
        ),
    )
    valores = []
    with ui.element("section").classes("gym-rejilla"):
        for icono, etiqueta in etiquetas:
            with ui.card().classes("gym-metrica"):
                ui.icon(icono, size="25px")
                valores.append(ui.label().classes("gym-metrica-valor"))
                ui.label(etiqueta).classes("gym-metrica-etiqueta")

    def actualizar_indicadores() -> None:
        datos = recepcion.indicadores()
        numeros = (
            datos.socios_activos,
            datos.entradas_hoy,
            datos.cuotas_proximas,
        )
        for etiqueta, numero in zip(valores, numeros):
            etiqueta.set_text(str(numero))

    fichas = recepcion.buscar_socios()
    with ui.card().classes("w-full max-w-2xl"):
        ui.label("Registrar entrada").classes("text-xl font-bold")
        selector = ui.select(
            options={
                ficha.id: f"{ficha.numero} · {ficha.nombre}"
                for ficha in fichas
            },
            label="Buscar por nombre o número de socio",
            with_input=True,
            clearable=True,
        ).classes("w-full")
        detalle = ui.column().classes("w-full")

    def mostrar_seleccion() -> None:
        detalle.clear()
        if selector.value is None:
            with detalle:
                ui.label("Selecciona un socio para consultar su estado.")
            return

        try:
            ficha = recepcion.obtener_ficha(selector.value)
        except SocioNoEncontrado as error:
            with detalle:
                ui.label(str(error))
            return

        solicitud_id = uuid4().hex

        def guardar_entrada(confirmar: bool = False) -> None:
            boton.disable()
            try:
                guardada = recepcion.registrar_entrada(
                    ficha.id,
                    solicitud_id,
                    confirmar_sin_cuota=confirmar,
                )
            except ConfirmacionCuotaRequerida as aviso:
                with ui.dialog() as dialogo, ui.card().classes("w-full max-w-md"):
                    ui.label(aviso.args[0]).classes("text-lg font-bold")
                    ui.label(f"¿Registrar la entrada de {ficha.nombre}?")

                    def confirmar_entrada() -> None:
                        dialogo.close()
                        guardar_entrada(confirmar=True)

                    with ui.row():
                        ui.button("Cancelar", on_click=dialogo.close).props("flat")
                        ui.button("Confirmar entrada", on_click=confirmar_entrada)

                dialogo.on_value_change(
                    lambda evento: boton.enable() if not evento.value else None
                )
                dialogo.open()
                return
            except (SocioInactivo, SocioNoEncontrado) as error:
                ui.notify(str(error), type="negative")
                mostrar_seleccion()
                return

            actualizar_indicadores()
            mensaje = "Entrada registrada." if guardada else "Entrada ya registrada."
            ui.notify(mensaje, type="positive")

        with detalle:
            ui.label(ficha.nombre).classes("text-lg font-bold")
            estado = "Activo" if ficha.activo else "Inactivo"
            ui.label(f"{estado} · {ficha.situacion_cuota}")
            if ficha.vigente_hasta is not None:
                ui.label(f"Cobertura hasta el {ficha.vigente_hasta:%d/%m/%Y}.")

            boton = ui.button(
                "Registrar entrada",
                icon="login",
                on_click=lambda: guardar_entrada(),
            )
            if not ficha.activo:
                boton.disable()
                ui.label("El socio está de baja y su entrada está bloqueada.").classes(
                    "text-orange-300"
                )

    selector.on_value_change(lambda _: mostrar_seleccion())
    mostrar_seleccion()
    actualizar_indicadores()


def mostrar_avisos(servicio: ServicioSociosCuotas) -> None:
    def actualizar_avisos() -> None:
        avisos = servicio.listar_avisos_cuotas()
        tabla.rows = avisos
        tabla.set_visibility(bool(avisos))
        mensaje_vacio.set_visibility(not avisos)

    ui.label("Avisos de cuota").classes("gym-titulo")
    ui.label("Socios activos cuya cuota no cubre el día de hoy.").classes(
        "gym-subtitulo"
    )

    with ui.row().classes("items-center gap-3"):
        ui.button(
            "Actualizar avisos",
            icon="refresh",
            on_click=actualizar_avisos,
        )
        ui.link("Ir a socios y cuotas", "/socios").classes("gym-accion")

    mensaje_vacio = ui.label("No hay cuotas que requieran atención.").classes(
        "gym-subtitulo"
    )

    tabla = ui.table(
        columns=[
            {"name": "numero", "label": "N.º de socio", "field": "numero"},
            {"name": "nombre", "label": "Socio", "field": "nombre"},
            {"name": "motivo", "label": "Motivo del aviso", "field": "motivo"},
        ],
        rows=[],
        row_key="numero",
        pagination=10,
    ).classes("w-full")

    actualizar_avisos()