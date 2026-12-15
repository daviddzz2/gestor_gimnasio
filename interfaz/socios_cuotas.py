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
    {"name": "fin_suscripcion", "label": "Fin de suscripción", "field": "fin_suscripcion"},
    {"name": "estado", "label": "Estado", "field": "estado"},
]


def mostrar_socios_cuotas(servicio: ServicioSociosCuotas) -> None:
    socios_registrados = []

    def filtrar_tabla() -> None:
        busqueda = (campo_busqueda.value or "").strip().casefold()
        tabla.selected = []
        tabla.rows = [
            {
                "id": socio.id,
                "numero": socio.numero,
                "nombre": socio.nombre,
                "contacto": socio.contacto,
                "fecha_alta": socio.fecha_alta.strftime("%d/%m/%Y"),
                "fin_suscripcion": (
                    socio.fin_suscripcion.strftime("%d/%m/%Y")
                    if socio.fin_suscripcion else "Sin cuota"
                ),
                "estado": "Activo" if socio.activo else "Inactivo",
            }
            for socio in socios_registrados
            if busqueda in socio.nombre.casefold() or busqueda in socio.numero.casefold()
        ]

    def actualizar_tabla() -> None:
        socios_registrados[:] = servicio.listar_socios()
        filtrar_tabla()

    def actualizar_seccion_cuotas() -> None:
        seccion_cuotas.clear()
        with seccion_cuotas:
            mostrar_cuotas(servicio, actualizar_tabla)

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

    def abrir_edicion() -> None:
        if not tabla.selected:
            ui.notify("Selecciona un socio en la tabla.", type="negative")
            return

        fila = tabla.selected[0]

        def guardar_cambios() -> None:
            try:
                servicio.editar_socio(
                    socio_id=fila["id"],
                    nombre=nombre_edicion.value or "",
                    contacto=contacto_edicion.value or "",
                )
            except (DatosSocioInvalidos, SocioNoEncontrado) as error:
                ui.notify(str(error), type="negative")
                return

            dialogo.close()
            actualizar_tabla()
            actualizar_seccion_cuotas()
            ui.notify("Ficha actualizada.", type="positive")

        with ui.dialog() as dialogo, ui.card().classes("w-full max-w-md"):
            ui.label(f"Editar socio {fila['numero']}").classes("text-lg font-semibold")
            nombre_edicion = ui.input(
                "Nombre completo", value=fila["nombre"]
            ).classes("w-full")
            contacto_edicion = ui.input(
                "Teléfono o correo", value=fila["contacto"]
            ).classes("w-full")

            with ui.row():
                ui.button("Cancelar", on_click=dialogo.close).props("flat")
                ui.button("Guardar cambios", on_click=guardar_cambios)

        dialogo.open()

    def abrir_baja() -> None:
        if not tabla.selected:
            ui.notify("Selecciona un socio en la tabla.", type="negative")
            return

        fila = tabla.selected[0]
        if fila["estado"] == "Inactivo":
            ui.notify("Este socio ya está de baja.")
            return

        def confirmar_baja() -> None:
            try:
                servicio.dar_de_baja(fila["id"])
            except SocioNoEncontrado as error:
                dialogo.close()
                actualizar_tabla()
                ui.notify(str(error), type="negative")
                return

            dialogo.close()
            actualizar_tabla()
            ui.notify("Socio dado de baja.", type="positive")

        with ui.dialog() as dialogo, ui.card().classes("w-full max-w-md"):
            ui.label(f"¿Dar de baja a {fila['nombre']}?")
            ui.label("Su ficha y su historial de pagos se conservarán.")

            with ui.row():
                ui.button("Cancelar", on_click=dialogo.close).props("flat")
                ui.button(
                    "Confirmar baja", on_click=confirmar_baja, color="negative"
                )

        dialogo.open()

    ui.label("Socios").classes("text-2xl font-bold")
    with ui.card().classes("w-full max-w-lg"):
        ui.label("Alta de socio").classes("text-lg font-semibold")
        campo_numero = ui.input("Número de socio").classes("w-full")
        campo_nombre = ui.input("Nombre completo").classes("w-full")
        campo_contacto = ui.input("Teléfono o correo").classes("w-full")
        ui.button("Guardar socio", on_click=guardar_socio)

    campo_busqueda = ui.input(
        "Buscar por nombre o número de socio"
    ).classes("w-full max-w-sm")
    tabla = ui.table(
        columns=COLUMNAS_SOCIOS,
        rows=[],
        row_key="id",
        selection="single",
        pagination=10,
        title="Socios registrados",
    ).classes("w-full")

    def abrir_ficha() -> None:
        if not tabla.selected:
            ui.notify("Selecciona un socio en la tabla.", type="negative")
            return
        socio_id = tabla.selected[0]["id"]
        ui.navigate.to(f"/socios/{socio_id}")

    with tabla.add_slot("top-right"):
        ui.button("Ver ficha", on_click=abrir_ficha).props("outline")
        ui.button("Editar socio", on_click=abrir_edicion)
        ui.button("Dar de baja", on_click=abrir_baja, color="negative")

    campo_busqueda.on_value_change(lambda _: filtrar_tabla())
    actualizar_tabla()

    ui.separator()
    seccion_cuotas = ui.column().classes("w-full")
    actualizar_seccion_cuotas()


def mostrar_cuotas(servicio: ServicioSociosCuotas, actualizar_socios=None) -> None:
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
        if actualizar_socios:
            actualizar_socios()
        ui.notify("Pago registrado.", type="positive")

    opciones_socios = {
        socio.id: f"{socio.numero} · {socio.nombre}"
        for socio in servicio.listar_socios()
        if socio.id is not None
    }

    ui.label("Cuotas").classes("text-2xl font-bold")
    with ui.card().classes("w-full max-w-lg"):
        selector_socio = ui.select(
            options=opciones_socios, label="Socio", with_input=True
        ).classes("w-full")
        campo_importe = ui.input("Importe en euros", placeholder="29,90").classes("w-full")
        campo_fecha_pago = ui.input(
            "Fecha de pago", value=date.today().isoformat()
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