from nicegui import ui

from interfaz.socios_cuotas import mostrar_socios_cuotas
from persistencia.base_datos import inicializar_base_datos
from persistencia.repositorio_socios_cuotas import RepositorioSociosCuotas
from servicios.socios_cuotas import ServicioSociosCuotas


def main() -> None:
    inicializar_base_datos()

    repositorio = RepositorioSociosCuotas()
    servicio = ServicioSociosCuotas(repositorio)

    @ui.page("/")
    def pagina_principal() -> None:
        mostrar_socios_cuotas(servicio)

    ui.run(title="Gestor de gimnasio", reload=False)


if __name__ == "__main__":
    main()