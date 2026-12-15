import json

from nicegui import ui

from servicios.reloj_simulacion import VELOCIDADES


PESTANAS = (
    ("Inicio", "/"), ("Socios y cuotas", "/socios"),
    ("Entrenadores", "/entrenadores"), ("Rutinas", "/rutinas"),
    ("Agenda de clases", "/agenda"), ("Asistencia", "/asistencia"),
    ("Avisos", "/avisos"), ("Informes", "/informes"),
    ("Entrenamiento personal", "/personal"), ("Nutrición", "/nutricion"),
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
.gym-reloj {width:100%;padding-block:8px;gap:8px;align-items:center;flex-wrap:wrap}
.gym-reloj-estado {color:#c7c9d0;font-size:13px}
.gym-reloj-velocidad {width:105px}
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
body[data-gym-vista=tablet] .gym-marco {max-width:768px}
body[data-gym-vista=movil] .gym-marco {max-width:390px;padding-inline:12px}
body[data-gym-vista=movil] .gym-rejilla {grid-template-columns:1fr}
body[data-gym-vista=movil] .gym-cal-grid {min-width:770px}
body[data-gym-vista=movil] .gym-contenido .q-table__container {max-width:100%}
body[data-gym-vista=ordenador] .gym-marco {max-width:1280px}
.gym-contenido > *, .gym-zona {min-width:0}
body:not(.body--dark) {background:#f7f8fa;color:#24272c}
body:not(.body--dark) .gym-cabecera {background:#fff;border-color:#e1e3e7}
body:not(.body--dark) .gym-nav a {color:#454b55}
body:not(.body--dark) .gym-nav a:hover,body:not(.body--dark) .gym-nav a:focus-visible {
  background:#f0f1f3;color:#202329
}
body:not(.body--dark) .gym-nav a.actual {background:#fff0e3;color:#d65c00}
body:not(.body--dark) .gym-reloj-estado {color:#5c626d}
body:not(.body--dark) .gym-portada {background:linear-gradient(112deg,#fff,#fff3e8);border-color:#f0c99f}
body:not(.body--dark) .q-card,body:not(.body--dark) .q-table__container {
  background:#fff;border-color:#e0e2e6;color:#24272c
}
body:not(.body--dark) .q-table th {background:#f0f2f5;color:#30343b}
body:not(.body--dark) .gym-metrica-boton.q-btn {
  background:#fff;border-color:#e0e2e6;color:#24272c
}
body:not(.body--dark) .gym-metrica-boton.q-btn .text-grey-4,
body:not(.body--dark) .text-grey-4 {color:#626a76!important}
body:not(.body--dark) .text-orange-4 {color:#d65c00!important}
@media (max-width:560px) {
  .gym-cabecera-controles .gym-marca {font-size:14px}
  .gym-contenido .q-tab-panel {padding:10px}
  .gym-contenido .q-table__container {max-width:100%}
}
</style>
"""


def aplicar_diseno():
    modo_oscuro = ui.dark_mode(True)
    ui.colors(primary="#ff862b")
    ui.add_head_html(ESTILOS)
    return modo_oscuro


def cabecera(ruta, reloj, gimnasio, modo_oscuro):
    with ui.element("header").classes("gym-cabecera"):
        with ui.column().classes("gym-marco"):
            with ui.row().classes("gym-cabecera-controles"):
                with ui.row().classes("gym-marca"):
                    ui.icon("fitness_center", size="22px")
                    ui.label("Gestor de gimnasio")
                boton_ajustes = ui.button("Ajustes", icon="settings").props("outline no-caps")
            with ui.dialog() as dialogo, ui.card().classes("w-full max-w-sm"):
                ui.label("Ajustes de interfaz").classes("text-xl font-bold")
                vista = ui.select(
                    {"ordenador": "Ordenador", "tablet": "Tablet", "movil": "Móvil"},
                    value="ordenador",
                    label="Vista",
                ).classes("w-full")
                tema = ui.select(
                    {"oscuro": "Oscuro", "claro": "Claro"},
                    value="oscuro",
                    label="Modo",
                ).classes("w-full")

                def cambiar_vista(evento):
                    valor = json.dumps(evento.value)
                    ui.run_javascript(
                        f"document.body.dataset.gymVista={valor}; "
                        f"localStorage.setItem('gymVista', {valor});"
                    )

                def cambiar_tema(evento):
                    modo_oscuro.value = evento.value == "oscuro"
                    valor = json.dumps(evento.value)
                    ui.run_javascript(f"localStorage.setItem('gymTema', {valor});")

                async def restaurar_ajustes():
                    preferencias = await ui.run_javascript(
                        "return {vista: localStorage.getItem('gymVista'), "
                        "tema: localStorage.getItem('gymTema')};"
                    )
                    vista_guardada = preferencias.get("vista")
                    tema_guardado = preferencias.get("tema")
                    vista.value = vista_guardada if vista_guardada in vista.options else "ordenador"
                    tema.value = tema_guardado if tema_guardado in tema.options else "oscuro"
                    modo_oscuro.value = tema.value == "oscuro"
                    ui.run_javascript(
                        f"document.body.dataset.gymVista={json.dumps(vista.value)};"
                    )

                vista.on_value_change(cambiar_vista)
                tema.on_value_change(cambiar_tema)
                boton_ajustes.on_click(dialogo.open)
                ui.context.client.on_connect(restaurar_ajustes)
                ui.button("Cerrar", on_click=dialogo.close).props("flat")
            with ui.row().classes("gym-reloj"):
                estado = ui.label().classes("gym-reloj-estado")
                velocidad = ui.select(
                    VELOCIDADES,
                    value=reloj.velocidad,
                    label="Velocidad",
                ).classes("gym-reloj-velocidad")
                iniciar = ui.button("Iniciar simulación", icon="play_arrow")
                pausar = ui.button("Pausar", icon="pause")
                real = ui.button("Usar hora real", icon="restart_alt").props("outline")

                def actualizar_reloj():
                    momento = reloj.ahora()
                    prefijo = "Simulación" if reloj.activa else "Hora real"
                    if reloj.activa:
                        gimnasio.procesar_asistencias_automaticas()
                        if reloj.en_marcha:
                            gimnasio.procesar_entradas_simuladas()
                        prefijo += (
                            f" en marcha · {VELOCIDADES[reloj.velocidad]}/s"
                            if reloj.en_marcha else " pausada"
                        )
                    estado.set_text(f"{prefijo}: {momento:%d/%m/%Y %H:%M:%S}")
                    iniciar.set_text(
                        "Reanudar simulación" if reloj.activa else "Iniciar simulación"
                    )
                    iniciar.set_visibility(not reloj.en_marcha)
                    pausar.set_visibility(reloj.en_marcha)
                    real.set_visibility(reloj.activa)

                iniciar.on_click(reloj.iniciar)
                pausar.on_click(reloj.pausar)
                real.on_click(reloj.usar_tiempo_real)
                velocidad.on_value_change(
                    lambda evento: reloj.cambiar_velocidad(evento.value)
                )
                ui.timer(1.0, actualizar_reloj)
                actualizar_reloj()
            with ui.element("nav").classes("gym-nav"):
                for nombre, destino in PESTANAS:
                    enlace = ui.link(nombre, destino)
                    if ruta == destino:
                        enlace.classes("actual").props('aria-current="page"')