from nicegui import ui

from excepciones import DatosSocioInvalidos, NumeroSocioDuplicado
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