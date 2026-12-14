from base64 import b64encode

from nicegui import ui

from servicios.gimnasio import ReglaGimnasio
from servicios.proveedores import MAX_IMAGEN, normalizar_imagen


def url_imagen(imagen):
    return "data:image/jpeg;base64," + b64encode(imagen).decode("ascii")


def subir_imagen(etiqueta, guardar):
    async def adjuntar(evento):
        try:
            imagen = normalizar_imagen(await evento.file.read())
        except ReglaGimnasio as error:
            ui.notify(str(error), type="negative")
            cargador.reset()
            return
        cargador.reset()
        guardar(imagen)

    cargador = ui.upload(
        label=etiqueta, auto_upload=True, max_file_size=MAX_IMAGEN,
        on_upload=adjuntar,
        on_rejected=lambda: ui.notify("Adjunta un JPG, PNG o WebP de hasta 5 MB.", type="negative"),
    ).props('accept=".jpg,.jpeg,.png,.webp"').classes("w-full max-w-sm")