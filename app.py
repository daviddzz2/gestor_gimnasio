import asyncio
import logging
import sqlite3
from datetime import datetime, timedelta

from nicegui import app as servidor, run, ui

from interfaz.bienestar import vista_nutricion, vista_personal, vista_profesores
from interfaz.mapa import vista_mapa
from interfaz.calendario import vista_calendario
from interfaz.proveedores import vista_equipamiento
from interfaz.diseno import aplicar_diseno, cabecera
from interfaz.panel import (
    vista_agenda, vista_avisos, vista_entrenadores,
    vista_ficha, vista_inicio, vista_rutinas,
)
from interfaz.socios_cuotas import mostrar_socios_cuotas
from persistencia.archivos import RepositorioArchivos
from persistencia.base_datos import RUTA_BASE_DATOS, inicializar_base_datos
from persistencia.datos_presentacion import asegurar_cuotas_iniciales
from persistencia.operaciones import Operaciones
from persistencia.repositorio_socios_cuotas import RepositorioSociosCuotas
from servicios.bienestar import CatalogoEntrenamiento, CatalogoNutricion
from servicios.exportacion import (
    guardar_exportaciones_diarias,
    preparar_historico_aforo,
    simular_prevision_aforo,
)
from servicios.gimnasio import Gimnasio, ZONA
from servicios.proveedores import ServicioProveedores
from servicios.reloj_simulacion import RelojSimulacion
from servicios.socios_cuotas import ServicioSociosCuotas


reloj_simulacion = RelojSimulacion()
LOG = logging.getLogger(__name__)


async def exportar_historicos_diarios(gimnasio):
    while True:
        try:
            await run.io_bound(
                guardar_exportaciones_diarias,
                gimnasio,
                RUTA_BASE_DATOS.parent / "exportaciones",
                datetime.now(ZONA).date(),
            )
        except (OSError, sqlite3.Error, ValueError):
            LOG.exception("No se pudieron guardar los históricos diarios.")
        await asyncio.sleep(24 * 60 * 60)


async def actualizar_prevision_para_simulacion(gimnasio):
    fecha_calculada = None
    while True:
        hoy = gimnasio.ahora().date()
        if hoy != fecha_calculada:
            hasta = hoy - timedelta(days=1)
            desde = hasta - timedelta(days=89)
            try:
                historico = await run.io_bound(
                    preparar_historico_aforo,
                    gimnasio,
                    desde.isoformat(),
                    hasta.isoformat(),
                )
                previsiones = await run.cpu_bound(
                    simular_prevision_aforo,
                    historico,
                    hasta.isoformat(),
                )
                gimnasio.establecer_prevision_aforo(previsiones)
            except ValueError as error:
                LOG.warning("No se pudo actualizar la previsión de aforo: %s", error)
                await asyncio.sleep(60)
                continue
            except (RuntimeError, sqlite3.Error):
                LOG.exception("Falló la actualización interna de la previsión de aforo.")
                await asyncio.sleep(60)
                continue
            fecha_calculada = hoy
        await asyncio.sleep(1)


def main():
    inicializar_base_datos()
    operaciones = Operaciones()
    operaciones.inicializar()
    asegurar_cuotas_iniciales(operaciones)
    archivos = RepositorioArchivos(operaciones)
    archivos.inicializar()
    proveedores = ServicioProveedores(archivos)
    catalogo = CatalogoEntrenamiento(operaciones)
    catalogo.inicializar()
    catalogo_nutricion = CatalogoNutricion(operaciones)
    gimnasio = Gimnasio(operaciones, reloj_simulacion.ahora)
    socios = ServicioSociosCuotas(RepositorioSociosCuotas())

    def registrar_pagina(ruta, titulo, contenido):
        @ui.page(ruta, title=f"{titulo} | Gestor de gimnasio")
        def pagina():
            modo_oscuro = aplicar_diseno()
            cabecera(ruta, reloj_simulacion, gimnasio, modo_oscuro)
            with ui.column().classes("gym-marco gym-contenido"):
                contenido()

    registrar_pagina("/", "Inicio", lambda: vista_inicio(gimnasio))
    registrar_pagina("/socios", "Socios y cuotas", lambda: mostrar_socios_cuotas(socios))
    registrar_pagina("/entrenadores", "Entrenadores", lambda: vista_entrenadores(gimnasio))
    registrar_pagina("/rutinas", "Rutinas", lambda: vista_rutinas(gimnasio))
    registrar_pagina("/agenda", "Agenda", lambda: vista_calendario(gimnasio))
    registrar_pagina("/asistencia", "Asistencia", lambda: vista_agenda(gimnasio, solo_asistencia=True))
    registrar_pagina("/avisos", "Avisos", lambda: vista_avisos(socios, gimnasio))
    registrar_pagina(
        "/equipamiento",
        "Equipamiento",
        lambda: vista_equipamiento(proveedores, gimnasio),
    )

    registrar_pagina("/personal", "Entrenamiento personal", lambda: vista_personal(catalogo))
    registrar_pagina("/profesores", "Profesores", lambda: vista_profesores(catalogo))
    registrar_pagina(
        "/nutricion",
        "Nutrición",
        lambda: vista_nutricion(socios, catalogo_nutricion),
    )
    registrar_pagina("/mapa", "Mapa del gimnasio", lambda: vista_mapa(gimnasio))

    @ui.page("/socios/{socio_id}", title="Ficha del socio | Gestor de gimnasio")
    def ficha(socio_id: int):
        modo_oscuro = aplicar_diseno()
        cabecera("/socios", reloj_simulacion, gimnasio, modo_oscuro)
        with ui.column().classes("gym-marco gym-contenido"):
            vista_ficha(gimnasio, socios, archivos, socio_id, catalogo_nutricion)

    tareas_fondo = []

    async def iniciar_tareas_fondo():
        tareas_fondo.extend((
            asyncio.create_task(exportar_historicos_diarios(gimnasio)),
            asyncio.create_task(actualizar_prevision_para_simulacion(gimnasio)),
        ))

    async def detener_tareas_fondo():
        for tarea in tareas_fondo:
            tarea.cancel()
        for tarea in tareas_fondo:
            try:
                await tarea
            except asyncio.CancelledError:
                pass

    servidor.on_startup(iniciar_tareas_fondo)
    servidor.on_shutdown(detener_tareas_fondo)
    ui.run(title="Gestor de gimnasio", host="127.0.0.1", reload=False)


if __name__ == "__main__":
    main()