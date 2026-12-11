from nicegui import ui

from persistencia.base_datos import inicializar_base_datos


def main() -> None:
    inicializar_base_datos()

    ui.label("Gestor de gimnasio").classes("text-2xl font-bold")
    ui.label("Base de datos preparada.")

    ui.run(title="Gestor de gimnasio", reload=False)


if __name__ == "__main__":
    main()