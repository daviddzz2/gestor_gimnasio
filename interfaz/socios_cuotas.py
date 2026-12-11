from datetime import date

from nicegui import ui

from excepciones import (
    DatosCuotaInvalidos,
    DatosSocioInvalidos,
    NumeroSocioDuplicado,
    SocioNoEncontrado,
)
from servicios.socios_cuotas import ServicioSociosCuotas


COLUMNAS_SOCIOS = [
    {"name": "numero", "label": "N.º de socio", "field": "numero"},
    {"name": "nombre", "label": "Nombre", "field": "nombre"},
    {"name": "contacto", "label": "Contacto", "field": "contacto"},
    {"name": "fecha_alta", "label": "Fecha de alta", "field": "fecha_alta"},
    {"name": "estado", "label": "Estado", "field": "estado"},
]


def mostrar_socios_cuotas(servicio: ServicioSociosCuotas) -> None:
    """Construye la pantalla de alta y listado de socios."""

    def actualizar_tabla() -> None:
        tabla.rows = [
            {
                "numero": socio.numero,
                "nombre": socio.nombre,
                "contacto": socio.contacto,
                "fecha_alta": socio.fecha_alta.strftime("%d/%m/%Y"),
                "estado": "Activo" if socio.activo else "Inactivo",
            }
            for socio in servicio.listar_socios()
        ]

    def guardar_socio() -> None:
        try:
            socio = servicio.dar_de_alta(
                numero=campo_numero.value or "",
                nombre=campo_nombre.value or "",
                contacto=campo_contacto.value or "",
            )
        except (DatosSocioInvalidos, NumeroSocioDuplicado) as error:
            ui.notify(str(error), type="negative")
            return

        campo_numero.value = ""
        campo_nombre.value = ""
        campo_contacto.value = ""
        actualizar_tabla()
        actualizar_seccion_cuotas()
        ui.notify(f"Socio {socio.numero} dado de alta.", type="positive")

    ui.label("Socios").classes("text-2xl font-bold")

    with ui.card().classes("w-full max-w-lg"):
        ui.label("Alta de socio").classes("text-lg font-semibold")
        campo_numero = ui.input("Número de socio").classes("w-full")
        campo_nombre = ui.input("Nombre completo").classes("w-full")
        campo_contacto = ui.input("Teléfono o correo").classes("w-full")
        ui.button("Guardar socio", on_click=guardar_socio)

    tabla = ui.table(
        columns=COLUMNAS_SOCIOS,
        rows=[],
        row_key="numero",
        pagination=10,
        title="Socios registrados",
    ).classes("w-full")

    actualizar_tabla()

    ui.separator()
    seccion_cuotas = ui.column().classes("w-full")

    def actualizar_seccion_cuotas() -> None:
        seccion_cuotas.clear()
        with seccion_cuotas:
            mostrar_cuotas(servicio)

    actualizar_seccion_cuotas()

def mostrar_cuotas(servicio: ServicioSociosCuotas) -> None:
    """Muestra el formulario de pago y el historial del socio seleccionado."""

    def actualizar_historial() -> None:
        socio_id = selector_socio.value
        if socio_id is None:
            tabla_cuotas.rows = []
            return

        filas = []
        for cuota in servicio.listar_cuotas_de_socio(socio_id):
            euros, centimos = divmod(cuota.importe_centimos, 100)
            filas.append(
                {
                    "id": cuota.id,
                    "importe": f"{euros},{centimos:02d} €",
                    "fecha_pago": cuota.fecha_pago.strftime("%d/%m/%Y"),
                    "inicio": cuota.inicio_periodo.strftime("%d/%m/%Y"),
                    "fin": cuota.fin_periodo.strftime("%d/%m/%Y"),
                }
            )

        tabla_cuotas.rows = filas

    def guardar_pago() -> None:
        socio_id = selector_socio.value
        if socio_id is None:
            ui.notify("Selecciona un socio.", type="negative")
            return

        try:
            fecha_pago = date.fromisoformat(campo_fecha_pago.value or "")
            inicio = date.fromisoformat(campo_inicio.value or "")
            fin = date.fromisoformat(campo_fin.value or "")
        except ValueError:
            ui.notify("Completa las tres fechas con valores válidos.", type="negative")
            return

        try:
            servicio.registrar_pago(
                socio_id=socio_id,
                importe=campo_importe.value or "",
                fecha_pago=fecha_pago,
                inicio_periodo=inicio,
                fin_periodo=fin,
            )
        except (DatosCuotaInvalidos, SocioNoEncontrado) as error:
            ui.notify(str(error), type="negative")
            return

        campo_importe.value = ""
        actualizar_historial()
        ui.notify("Pago registrado.", type="positive")

    opciones_socios = {
        socio.id: f"{socio.numero} · {socio.nombre}"
        for socio in servicio.listar_socios()
        if socio.id is not None
    }

    ui.label("Cuotas").classes("text-2xl font-bold")

    with ui.card().classes("w-full max-w-lg"):
        selector_socio = ui.select(
            options=opciones_socios,
            label="Socio",
            with_input=True,
        ).classes("w-full")

        campo_importe = ui.input(
            "Importe en euros",
            placeholder="29,90",
        ).classes("w-full")

        campo_fecha_pago = ui.input(
            "Fecha de pago",
            value=date.today().isoformat(),
        ).props("type=date stack-label").classes("w-full")

        campo_inicio = ui.input("Inicio del periodo").props(
            "type=date stack-label"
        ).classes("w-full")

        campo_fin = ui.input("Fin del periodo").props(
            "type=date stack-label"
        ).classes("w-full")

        ui.button("Registrar pago", on_click=guardar_pago)

    tabla_cuotas = ui.table(
        columns=[
            {"name": "importe", "label": "Importe", "field": "importe"},
            {"name": "fecha_pago", "label": "Fecha de pago", "field": "fecha_pago"},
            {"name": "inicio", "label": "Desde", "field": "inicio"},
            {"name": "fin", "label": "Hasta", "field": "fin"},
        ],
        rows=[],
        row_key="id",
        pagination=10,
        title="Historial de pagos",
    ).classes("w-full")

    selector_socio.on_value_change(lambda _: actualizar_historial())