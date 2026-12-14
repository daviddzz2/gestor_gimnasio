from nicegui import ui

from interfaz.diseno import aplicar_diseno, cabecera
from interfaz.panel import mostrar_avisos, mostrar_inicio
from interfaz.socios_cuotas import mostrar_socios_cuotas
from persistencia.base_datos import inicializar_base_datos
from persistencia.repositorio_asistencia import RepositorioAsistencia
from persistencia.repositorio_socios_cuotas import RepositorioSociosCuotas
from servicios.recepcion import ServicioRecepcion
from servicios.socios_cuotas import ServicioSociosCuotas


def main() -> None:
    inicializar_base_datos()

    repositorio_asistencia = RepositorioAsistencia()
    repositorio_asistencia.inicializar()

    recepcion = ServicioRecepcion(repositorio_asistencia)
    socios_cuotas = ServicioSociosCuotas(RepositorioSociosCuotas())

    @ui.page("/", title="Inicio | Gestor de gimnasio")
    def pagina_inicio() -> None:
        aplicar_diseno()
        cabecera("/")
        with ui.column().classes("gym-contenido"):
            mostrar_inicio(recepcion)

    @ui.page("/socios", title="Socios y cuotas | Gestor de gimnasio")
    def pagina_socios() -> None:
        aplicar_diseno()
        cabecera("/socios")
        with ui.column().classes("gym-contenido"):
            ui.label("Socios y cuotas").classes("gym-titulo")
            mostrar_socios_cuotas(socios_cuotas)

    @ui.page("/avisos", title="Avisos | Gestor de gimnasio")
    def pagina_avisos() -> None:
        aplicar_diseno()
        cabecera("/avisos")
        with ui.column().classes("gym-contenido"):
            mostrar_avisos(socios_cuotas)

    ui.run(title="Gestor de gimnasio", reload=False)


if __name__ == "__main__":
    main()