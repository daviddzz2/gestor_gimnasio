from nicegui import ui


ESTILOS = """
<style>
    :root {
        --gym-fondo: #101113;
        --gym-panel: #191b1e;
        --gym-borde: #303238;
        --gym-texto: #f7f7f8;
        --gym-secundario: #b7b9c1;
        --gym-naranja: #ff862b;
    }

    body.body--dark {
        background: var(--gym-fondo);
        color: var(--gym-texto);
    }

    .nicegui-content {
        padding: 0;
        gap: 0;
    }

    .gym-cabecera {
        width: 100%;
        background: #151619;
        border-bottom: 1px solid var(--gym-borde);
    }

    .gym-cabecera-interior,
    .gym-contenido {
        width: min(100%, 1200px);
        margin: 0 auto;
        padding-left: clamp(16px, 4vw, 40px);
        padding-right: clamp(16px, 4vw, 40px);
    }

    .gym-cabecera-interior {
        padding-top: 16px;
        gap: 12px;
    }

    .gym-marca {
        align-items: center;
        gap: 10px;
        font-size: 17px;
        font-weight: 800;
    }

    .gym-marca-icono {
        background: var(--gym-naranja);
        color: #141414;
        border-radius: 10px;
        padding: 8px;
    }

    .gym-navegacion {
        width: 100%;
        gap: 6px;
        flex-wrap: nowrap;
        overflow-x: auto;
    }

    .gym-pestana {
        display: inline-flex;
        align-items: center;
        flex-shrink: 0;
        padding: 11px 14px;
        border-bottom: 3px solid transparent;
        border-radius: 8px 8px 0 0;
        color: var(--gym-secundario);
        font-weight: 650;
        text-decoration: none;
    }

    .gym-pestana:hover,
    .gym-pestana:focus-visible {
        background: #242529;
        color: var(--gym-texto);
    }

    .gym-pestana-activa {
        color: var(--gym-naranja);
        border-bottom-color: var(--gym-naranja);
        background: #292019;
    }

    .gym-contenido {
        padding-top: 28px;
        padding-bottom: 48px;
        gap: 22px;
    }

    .gym-portada {
        width: 100%;
        padding: clamp(22px, 5vw, 48px);
        border: 1px solid #684124;
        border-radius: 20px;
        background: linear-gradient(115deg, #191b1e 40%, #382618);
        gap: 14px;
    }

    .gym-titulo {
        font-size: clamp(30px, 5vw, 48px);
        font-weight: 850;
        line-height: 1.08;
        letter-spacing: -0.035em;
    }

    .gym-subtitulo {
        max-width: 62ch;
        color: var(--gym-secundario);
        font-size: 16px;
        line-height: 1.5;
    }

    .gym-rejilla {
        display: grid;
        width: 100%;
        grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr));
        gap: 14px;
    }

    .gym-metrica {
        width: 100%;
        padding: 20px;
        gap: 7px;
    }

    .gym-metrica .q-icon {
        color: var(--gym-naranja);
    }

    .gym-metrica-valor {
        font-size: 32px;
        font-weight: 800;
        line-height: 1.1;
    }

    .gym-metrica-etiqueta {
        color: var(--gym-secundario);
    }

    .gym-contenido .q-card,
    .gym-contenido .q-table__container,
    .q-dialog .q-card {
        background: var(--gym-panel);
        border: 1px solid var(--gym-borde);
        border-radius: 14px;
    }

    .gym-contenido .q-table th {
        color: var(--gym-secundario);
        background: #202226;
    }

    .gym-contenido .q-table tbody tr:hover {
        background: #25272b;
    }

    .gym-contenido .q-btn.bg-primary,
    .q-dialog .q-btn.bg-primary {
        color: #151515 !important;
        font-weight: 750;
    }

    .gym-accion {
        display: inline-flex;
        padding: 10px 15px;
        border: 1px solid var(--gym-borde);
        border-radius: 9px;
        color: var(--gym-texto);
        font-weight: 700;
        text-decoration: none;
    }

    .gym-accion:hover,
    .gym-accion:focus-visible {
        border-color: var(--gym-naranja);
    }

    .gym-accion-principal {
        background: var(--gym-naranja);
        border-color: var(--gym-naranja);
        color: #151515;
    }

    .gym-rejilla + .q-separator {
        width: 100%;
    }
</style>
"""


def aplicar_diseno() -> None:
    ui.dark_mode(True)
    ui.colors(primary="#ff862b")
    ui.add_head_html(ESTILOS)


def cabecera(ruta_actual: str) -> None:
    pestanas = (
        ("Inicio", "/"),
        ("Socios y cuotas", "/socios"),
        ("Avisos", "/avisos"),
    )

    with ui.element("header").classes("gym-cabecera"):
        with ui.column().classes("gym-cabecera-interior"):
            with ui.row().classes("gym-marca"):
                ui.icon("fitness_center", size="22px").classes("gym-marca-icono")
                ui.label("Gestor de gimnasio")

            with ui.element("nav").classes("gym-navegacion flex"):
                for nombre, ruta in pestanas:
                    enlace = ui.link(nombre, ruta).classes("gym-pestana")
                    if ruta == ruta_actual:
                        enlace.classes("gym-pestana-activa").props('aria-current="page"')