import re
from io import BytesIO

from PIL import Image, ImageOps

from servicios.gimnasio import ReglaGimnasio, instante, requerido


TIPOS_SOLICITUD = ("Pedir equipamiento", "Comunicar avería", "Solicitar presupuesto", "Pedir mantenimiento")
MAX_IMAGEN = 5 * 1024 * 1024


def normalizar_imagen(contenido: bytes) -> bytes:
    if len(contenido) > MAX_IMAGEN:
        raise ReglaGimnasio("La imagen debe pesar 5 MB o menos.")
    try:
        with Image.open(BytesIO(contenido), formats=["JPEG", "PNG", "WEBP"]) as imagen:
            if imagen.width * imagen.height > 25_000_000:
                raise ReglaGimnasio("La imagen tiene demasiados píxeles. Redúcela y vuelve a adjuntarla.")
            imagen = ImageOps.exif_transpose(imagen)
            imagen.thumbnail((1400, 1400))
            salida = BytesIO()
            imagen.convert("RGB").save(salida, format="JPEG", quality=86)
            return salida.getvalue()
    except (OSError, Image.DecompressionBombError) as error:
        raise ReglaGimnasio("Adjunta una imagen JPG, PNG o WebP válida.") from error


class ServicioProveedores:
    def __init__(self, repositorio):
        self.repositorio = repositorio

    def registrar(self, tipo, proveedor, correo, asunto, descripcion,
                  equipo=None, ubicacion=None, cantidad=None, imagen=None):
        if tipo not in TIPOS_SOLICITUD:
            raise ReglaGimnasio("Selecciona un tipo de solicitud.")
        proveedor = requerido(proveedor, "Proveedor")
        asunto = requerido(asunto, "Asunto")
        descripcion = requerido(descripcion, "Descripción")
        correo = (correo or "").strip()
        if correo and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", correo):
            raise ReglaGimnasio("Introduce un correo válido o déjalo vacío.")
        fecha = instante()
        incidencia = None
        if tipo == "Comunicar avería":
            incidencia = (
                requerido(equipo, "Máquina"), requerido(ubicacion, "Ubicación"),
                descripcion, fecha,
            )
        unidades = None
        if tipo == "Pedir equipamiento":
            if cantidad is None or cantidad < 1 or int(cantidad) != cantidad:
                raise ReglaGimnasio("Indica un número entero y positivo de unidades.")
            unidades = int(cantidad)
        self.repositorio.guardar_solicitud(
            (tipo, proveedor, correo, asunto, descripcion, unidades, imagen, fecha),
            incidencia,
        )

    def eliminar(self, solicitud_id):
        if not self.repositorio.eliminar_solicitud(solicitud_id):
            raise ReglaGimnasio("La solicitud ya no existe.")