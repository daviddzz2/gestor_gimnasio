import json

from nicegui import ui


PESTANAS = (
    ("Inicio", "/"), ("Socios y cuotas", "/socios"),
    ("Entrenadores", "/entrenadores"), ("Rutinas", "/rutinas"),
    ("Agenda de clases", "/agenda"), ("Asistencia", "/asistencia"),
    ("Avisos", "/avisos"), ("Informes", "/informes"),
    ("Entrenamiento personal", "/personal"), ("Profesores", "/profesores"),
    ("Nutrición", "/nutricion"), ("Mapa", "/mapa"),
    ("Equipamiento", "/equipamiento"), ("Proveedores", "/proveedores"),
)

ESTILOS = """
<style>
body.body--dark { background:#101113; color:#f7f7f8; }
.nicegui-content { padding:0; gap:0; }
.gym-cabecera { width:100%; background:#151619; border-bottom:1px solid #303238; }
.gym-marco { width:min(100%,1280px); margin:auto; padding-inline:clamp(16px,4vw,36px); }
.gym-contenido { padding-block:28px 48px; gap:18px; }
.gym-marca { font-weight:800; font-size:17px; align-items:center; padding-top:16px; }
.gym-marca .q-icon { color:#151515; background:#ff862b; padding:8px; border-radius:9px; }
.gym-nav { display:flex; overflow-x:auto; width:100%; gap:4px; }
.gym-nav a { padding:12px 10px; white-space:nowrap; text-decoration:none; color:#c7c9d0;
             border-bottom:3px solid transparent; font-weight:650; }
.gym-nav a:hover,.gym-nav a:focus-visible { background:#28282c; color:white; }
.gym-nav a.actual { border-color:#ff862b; color:#ff862b; background:#282019; }
.gym-titulo { font-size:clamp(27px,4vw,46px); font-weight:850; letter-spacing:-.03em; }
.gym-portada { padding:clamp(20px,4vw,40px); background:linear-gradient(112deg,#191b1e,#382618);
               border:1px solid #684124; border-radius:18px; width:100%; }
.gym-rejilla { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));
               width:100%; gap:14px; }
.q-card,.q-table__container { background:#191b1e; border:1px solid #303238; border-radius:13px; }
.q-table th { background:#222429; color:#e7e7ea; }
.q-btn.bg-primary { color:#141414!important; font-weight:750; }

.gym-metrica-boton.q-btn {width:100%;padding:16px;background:#191b1e;border:1px solid #303238;
                         border-radius:14px;color:#f7f7f8;}
.gym-metrica-boton.q-btn:hover {border-color:#ff862b;}
.gym-cabecera-controles {width:100%;justify-content:space-between;align-items:center;gap:12px}
.gym-selector-vista {width:140px;max-width:100%}
body[data-gym-vista=tablet] .gym-marco {max-width:768px}
body[data-gym-vista=movil] .gym-marco {max-width:390px;padding-inline:12px}
body[data-gym-vista=movil] .gym-rejilla {grid-template-columns:1fr}
body[data-gym-vista=movil] .gym-cal-grid {min-width:770px}
body[data-gym-vista=movil] .gym-contenido .q-table__container {max-width:100%}
body[data-gym-vista=ordenador] .gym-marco {max-width:1280px}
.gym-contenido > *, .gym-zona {min-width:0}
@media (max-width:560px) {
  .gym-cabecera-controles .gym-marca {font-size:14px}
  .gym-contenido .q-tab-panel {padding:10px}
  .gym-contenido .q-table__container {max-width:100%}
}
</style>
"""


def aplicar_diseno():
    ui.dark_mode(True)
    ui.colors(primary="#ff862b")
    ui.add_head_html(ESTILOS)


def cabecera(ruta):
    with ui.element("header").classes("gym-cabecera"):
        with ui.column().classes("gym-marco"):
            with ui.row().classes("gym-cabecera-controles"):
                with ui.row().classes("gym-marca"):
                    ui.icon("fitness_center", size="22px")
                    ui.label("Gestor de gimnasio")
                selector = ui.select(
                    {"auto": "Automático", "ordenador": "Ordenador",
                     "tablet": "Tablet", "movil": "Móvil"},
                    value="auto", label="Vista",
                ).classes("gym-selector-vista")

                def cambiar_vista(evento):
                    valor = json.dumps(evento.value)
                    ui.run_javascript(
                        f"document.body.dataset.gymVista={valor}; "
                        f"localStorage.setItem('gymVista', {valor});"
                    )

                async def restaurar_vista():
                    valor = await ui.run_javascript(
                        "return localStorage.getItem('gymVista') || 'auto';"
                    )
                    if valor in selector.options:
                        selector.value = valor
                    ui.run_javascript(
                        f"document.body.dataset.gymVista={json.dumps(selector.value)};"
                    )

                selector.on_value_change(cambiar_vista)
                ui.context.client.on_connect(restaurar_vista)
            with ui.element("nav").classes("gym-nav"):
                for nombre, destino in PESTANAS:
                    enlace = ui.link(nombre, destino)
                    if ruta == destino:
                        enlace.classes("actual").props('aria-current="page"')