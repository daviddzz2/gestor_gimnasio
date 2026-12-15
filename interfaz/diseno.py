import json

from nicegui import ui

from servicios.reloj_simulacion import VELOCIDADES


PESTANAS = (
    ("Inicio", "/"), ("Socios y cuotas", "/socios"),
    ("Entrenadores", "/entrenadores"), ("Rutinas", "/rutinas"),
    ("Agenda de clases", "/agenda"), ("Asistencia", "/asistencia"),
    ("Avisos", "/avisos"),
    ("Entrenamiento personal", "/personal"), ("Nutrición", "/nutricion"),
    ("Equipamiento", "/equipamiento"),
)

ESTILOS = """
<style>
body.body--dark {
  background:#101113;
  color:#f7f7f8;
  --gym-accent:#ff862b;
  --gym-accent-text:#ff862b;
  --gym-text-muted:#c2c5ce;
  --gym-field-muted:#b8bdc7;
  --gym-calendar-bg:#1b1c20;
  --gym-calendar-outside:#151619;
  --gym-calendar-tag:#263038;
}
.nicegui-content { width:100%; min-width:0; padding:0; gap:0; }
.gym-cabecera { width:100%; background:#151619; border-bottom:1px solid #303238; }
.gym-marco { width:min(100%,1280px); min-width:0; margin:auto; padding-inline:clamp(16px,4vw,36px); }
.gym-contenido { min-width:0; padding-block:28px 48px; gap:18px; }
.gym-marca { font-weight:800; font-size:17px; align-items:center; padding-top:16px; }
.gym-marca .q-icon { color:#151515; background:var(--gym-accent); padding:8px; border-radius:9px; }
.gym-nav { display:flex; flex-wrap:wrap; width:100%; min-width:0; gap:4px; }
.gym-nav a { padding:12px 10px; white-space:nowrap; text-decoration:none; color:#c7c9d0;
             border-bottom:3px solid transparent; font-weight:650; }
.gym-nav a:hover,.gym-nav a:focus-visible { background:#28282c; color:white; }
.gym-nav a.actual { border-color:var(--gym-accent); color:var(--gym-accent); background:#282019; }
.gym-reloj {width:100%;padding-block:8px;gap:8px;align-items:center;flex-wrap:wrap}
.gym-reloj-estado {color:#c7c9d0;font-size:13px}
.gym-reloj-velocidad {width:160px;min-width:160px;flex:0 0 160px}
.gym-titulo { font-size:clamp(27px,4vw,46px); font-weight:850; letter-spacing:-.03em; }
.gym-portada { padding:clamp(20px,4vw,40px); background:linear-gradient(112deg,#191b1e,#382618);
               border:1px solid #684124; border-radius:18px; width:100%; }
.gym-rejilla { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));
               width:100%; gap:14px; }
.q-card,.q-table__container { background:#191b1e; border:1px solid #303238; border-radius:13px; }
.q-table th { background:#222429; color:#e7e7ea; }
.q-btn.bg-primary { font-weight:750; }

.gym-metrica-boton.q-btn {width:100%;padding:16px;background:#191b1e;border:1px solid #303238;
                         border-radius:14px;color:#f7f7f8;}
.gym-metrica-boton.q-btn:hover {border-color:var(--gym-accent);}
.gym-cabecera-controles {width:100%;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.gym-header-acciones {align-items:center;gap:6px}
.gym-mobile-only {display:none!important}
.gym-tabla-movil {display:none;width:100%;min-width:0;gap:10px}
.gym-fila-tabla {min-width:0;overflow-wrap:anywhere}
.gym-campo-tabla {display:grid;grid-template-columns:minmax(5.5rem,.65fr) minmax(0,1.35fr);
                  gap:10px;align-items:start;width:100%;min-width:0}
.gym-campo-tabla-valor {min-width:0;overflow-wrap:anywhere;text-align:right}
.gym-card-socio {min-width:0;overflow-wrap:anywhere}
.gym-card-socio .q-btn__content {white-space:normal}
.gym-card-actions {display:flex;flex-wrap:wrap;gap:8px}
.gym-card-actions .q-btn {flex:1 1 auto}
body[data-gym-vista=tablet] .gym-tabla-escritorio,
body[data-gym-vista=movil] .gym-tabla-escritorio {display:none!important}
body[data-gym-vista=tablet] .gym-tabla-movil,
body[data-gym-vista=movil] .gym-tabla-movil {display:grid!important}
body[data-gym-vista=movil] .gym-mobile-only {display:inline-flex!important}
body[data-gym-vista=movil] .gym-nav {display:none}
body[data-gym-vista=movil] .gym-contenido .row {flex-wrap:wrap;max-width:100%}
body[data-gym-vista=movil] .gym-contenido .q-field {min-width:0;max-width:100%}
body[data-gym-vista=movil] .q-tabs__content {flex-wrap:wrap;height:auto}
body[data-gym-vista=movil] .q-tab {flex:1 1 100%;max-width:100%;white-space:normal}
body[data-gym-vista=movil] .q-tabs__arrow {display:none}
body[data-gym-vista=movil] .gym-menu-movil {width:min(360px,calc(100vw - 24px))}
body[data-gym-vista=tablet] .gym-marco {max-width:768px}
body[data-gym-vista=movil] .gym-marco {max-width:390px;padding-inline:12px}
body[data-gym-vista=movil] .gym-rejilla {grid-template-columns:1fr}
body[data-gym-vista=ordenador] .gym-marco {max-width:1280px}
.gym-contenido > *, .gym-zona {min-width:0}
img, video, canvas, svg {max-width:100%}
.gym-contenido .row {max-width:100%;min-width:0;flex-wrap:wrap}
.gym-contenido .row > * {min-width:0;max-width:100%}
.gym-contenido .q-field {max-width:100%}
.gym-opciones-asistente {
  display:grid;
  grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));
  gap:12px;
  width:100%;
  min-width:0;
}
.gym-opciones-asistente .q-field {width:100%;min-width:0}
.q-select .q-field__control {height:auto;min-height:56px}
.q-select .q-field__native {
  height:auto;
  min-height:56px;
  white-space:normal;
}
.q-select .q-field__label {
  white-space:normal!important;
  overflow-wrap:anywhere;
  line-height:1.15;
}
.q-select .q-field__native .ellipsis,
.q-select .q-select__selected {
  white-space:normal!important;
  overflow-wrap:anywhere;
  text-overflow:clip;
}
.gym-reloj-velocidad .q-field__label,
.gym-reloj-velocidad .q-field__native,
.gym-reloj-velocidad .q-field__native .ellipsis,
.gym-reloj-velocidad .q-select__selected {
  white-space:nowrap!important;
  overflow-wrap:normal;
  text-overflow:clip;
}
.q-menu .q-item {height:auto;min-height:48px}
.q-menu .q-item__section--main {min-width:0}
.q-menu .q-item__label {
  white-space:normal!important;
  overflow-wrap:anywhere;
  text-overflow:clip;
  line-height:1.3;
}
.gym-contenido .q-btn__content {white-space:normal}
body:not(.body--dark) {background:#f7f8fa;color:#24272c}
body:not(.body--dark) {
  --gym-accent:#e2731b;
  --gym-accent-text:#b64f08;
  --gym-text-muted:#555d68;
  --gym-field-muted:#535b66;
  --gym-calendar-bg:#fff;
  --gym-calendar-outside:#f0f2f5;
  --gym-calendar-tag:#f0f2f5;
}
body:not(.body--dark) .gym-cabecera {background:#fff;border-color:#e1e3e7}
body:not(.body--dark) .gym-nav a {color:#454b55}
body:not(.body--dark) .gym-nav a:hover,body:not(.body--dark) .gym-nav a:focus-visible {
  background:#f0f1f3;color:#202329
}
body:not(.body--dark) .gym-nav a.actual {
  background:#fff0e3;color:#b64f08;border-color:var(--gym-accent)
}
body:not(.body--dark) .gym-reloj-estado {color:#5c626d}
body:not(.body--dark) .gym-portada {background:linear-gradient(112deg,#fff,#fff3e8);border-color:#f0c99f}
body:not(.body--dark) .gym-marca .q-icon {background:var(--gym-accent)}
body:not(.body--dark) .q-card,body:not(.body--dark) .q-table__container {
  background:#fff;border-color:#e0e2e6;color:#24272c
}
body:not(.body--dark) .q-table th {background:#f0f2f5;color:#30343b}
body.body--dark #app .q-btn.bg-primary.text-white .q-btn__content,
body:not(.body--dark) #app .q-btn.bg-primary.text-white .q-btn__content {
  color:#141414!important
}
body:not(.body--dark) .gym-metrica-boton.q-btn {
  background:#fff;border-color:#e0e2e6;color:#24272c
}
body.body--dark #app .gym-text-muted {color:var(--gym-text-muted)!important}
body:not(.body--dark) #app .gym-text-muted {color:var(--gym-text-muted)!important}
body.body--dark #app .gym-text-accent,
body:not(.body--dark) #app .gym-text-accent {color:var(--gym-accent-text)!important}
body:not(.body--dark) #app .q-field__label,
body.body--dark #app .q-field__label {color:var(--gym-field-muted)!important}
#app .q-field:not(.q-field--focused) .q-field__native::placeholder,
#app .q-field:not(.q-field--focused) .q-field__input::placeholder {
  color:transparent!important
}
#app .q-field.q-field--focused .q-field__native::placeholder,
#app .q-field.q-field--focused .q-field__input::placeholder {
  color:var(--gym-field-muted)!important
}
body:not(.body--dark) .gym-menu-movil .q-btn.actual {background:#fff0e3;color:#b64f08}
@media (max-width:850px) {
  .gym-tabla-escritorio {display:none!important}
  .gym-tabla-movil {display:grid}
  .gym-menu-movil {width:min(360px,calc(100vw - 24px))}
}
@media (max-width:640px) {
  .gym-nav {display:none}
  .gym-mobile-only {display:inline-flex!important}
  .gym-cabecera-controles .gym-marca {font-size:14px}
  .gym-cabecera-controles {gap:6px}
  .gym-header-acciones .q-btn .block {display:none}
  .row {max-width:100%;min-width:0;flex-wrap:wrap}
  .row > * {min-width:0;max-width:100%}
  .row > .q-field {flex:1 1 100%;width:100%}
  .q-field {min-width:0;max-width:100%}
  .q-btn__content {white-space:normal}
  .gym-marco {padding-inline:12px}
  .gym-contenido {padding-block:16px 32px;gap:14px}
  .gym-contenido .row {gap:8px;align-items:stretch}
  .gym-contenido .row > .q-field {flex:1 1 100%;width:100%}
  .gym-contenido .q-field {min-width:0}
  .gym-tabla-movil {grid-template-columns:minmax(0,1fr)}
  .gym-contenido .q-tabs__content {flex-wrap:wrap;height:auto}
  .gym-contenido .q-tab {flex:1 1 100%;max-width:100%;white-space:normal}
  .gym-contenido .q-tabs__arrow {display:none}
  .gym-contenido .q-tab-panel {padding:10px}
}
@media (max-width:360px) {
  .gym-marca {font-size:13px}
  .gym-campo-tabla {grid-template-columns:minmax(4.5rem,.65fr) minmax(0,1.35fr);gap:6px}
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
                with ui.row().classes("gym-header-acciones"):
                    boton_navegacion = ui.button(icon="menu").props(
                        'flat round aria-label="Abrir navegación"'
                    ).classes("gym-mobile-only")
                    boton_ajustes = ui.button("Ajustes", icon="settings").props(
                        "outline no-caps"
                    )
            with ui.dialog() as menu_dialogo, ui.card().classes(
                "gym-menu-movil w-full"
            ):
                ui.label("Secciones").classes("text-xl font-bold")

                def navegar(destino):
                    menu_dialogo.close()
                    ui.navigate.to(destino)

                for nombre, destino in PESTANAS:
                    opcion = ui.button(
                        nombre, on_click=lambda ruta=destino: navegar(ruta)
                    ).props("flat no-caps align=left").classes("w-full")
                    if ruta == destino:
                        opcion.classes("actual")

                ui.button("Cerrar", on_click=menu_dialogo.close).props("flat")
            boton_navegacion.on_click(menu_dialogo.open)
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
                    color_primario = "#ff862b" if evento.value == "oscuro" else "#e2731b"
                    ui.run_javascript(
                        f"document.body.style.setProperty('--q-primary', "
                        f"{json.dumps(color_primario)}); "
                        f"localStorage.setItem('gymTema', {valor});"
                    )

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
                    color_primario = "#ff862b" if tema.value == "oscuro" else "#e2731b"
                    ui.run_javascript(
                        f"document.body.dataset.gymVista={json.dumps(vista.value)}; "
                        f"document.body.style.setProperty('--q-primary', "
                        f"{json.dumps(color_primario)});"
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