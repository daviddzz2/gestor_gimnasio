import asyncio

from nicegui import ui

from interfaz.panel import ejecutar, selector, subtitulo, tabla
from servicios.bienestar import MENUS, RUTINAS, generar_menu, generar_rutina


def vista_profesores(catalogo):
    ui.label("Profesores").classes("gym-titulo")

    @ui.refreshable
    def listado():
        filas = catalogo.profesores()
        if not filas:
            ui.label("Da de alta a un profesor desde Entrenadores.")
            ui.button(
                "Abrir Entrenadores",
                on_click=lambda: ui.navigate.to("/entrenadores"),
            ).props("outline no-caps")
            return

        with ui.element("section").classes("gym-rejilla"):
            for profesor in filas:
                with ui.card().classes("w-full"):
                    ui.icon("person", size="30px").classes("text-orange-4")
                    subtitulo(profesor["nombre"])
                    ui.label(profesor["especialidad"])
                    ui.label("Activo" if profesor["activo"] else "Inactivo")
                    ui.button(
                        "Ver ficha", on_click=lambda p=profesor: abrir_ficha(p)
                    ).props("outline")

    def abrir_ficha(profesor):
        with ui.dialog() as dialogo, ui.card().classes("w-full max-w-lg"):
            subtitulo(profesor["nombre"])
            ui.label(profesor["especialidad"])
            ui.label("Activo" if profesor["activo"] else "Inactivo")
            ui.label(f"Clases en agenda: {profesor['clases_agendadas'] or 'Sin sesiones registradas'}")
            clases = ui.input("Clases que puede impartir", value=profesor["clases"]).classes("w-full")
            horario = ui.input("Horario", value=profesor["horario"]).classes("w-full")
            contacto = ui.input("Contacto", value=profesor["contacto"]).classes("w-full")

            def cerrar():
                dialogo.close()
                listado.refresh()

            with ui.row():
                ui.button("Cerrar", on_click=dialogo.close).props("flat")
                ui.button("Guardar ficha", on_click=lambda: ejecutar(
                    lambda: catalogo.guardar_perfil(
                        profesor["id"], contacto.value, clases.value, horario.value
                    ),
                    cerrar,
                ))
        dialogo.open()

    listado()


def vista_personal(catalogo):
    ui.label("Entrenamiento personal").classes("gym-titulo")

    @ui.refreshable
    def oferta():
        profesores = [p for p in catalogo.profesores() if p["activo"]]
        planes = catalogo.planes()
        if not planes:
            ui.button("Cargar entrenadores y planes de ejemplo", on_click=lambda: ejecutar(
                catalogo.cargar_ejemplos, oferta.refresh
            )).props("outline")
        if not profesores:
            ui.label("Da de alta a un entrenador para añadir sus planes y horarios.")
            ui.button(
                "Abrir Entrenadores",
                on_click=lambda: ui.navigate.to("/entrenadores"),
            ).props("outline no-caps")
            return
        with ui.element("section").classes("gym-rejilla"):
            for profesor in profesores:
                with ui.card().classes("w-full"):
                    subtitulo(profesor["nombre"])
                    ui.label(profesor["especialidad"])
                    ui.label(profesor["horario"] or "Horario general por definir")
                    ui.button(
                        "Ver planes", on_click=lambda p=profesor: abrir_planes(p, planes)
                    ).props("outline")
        ui.button("Añadir un plan", icon="add", on_click=lambda: nuevo_plan(profesores))

    def abrir_planes(profesor, planes):
        with ui.dialog() as dialogo, ui.card().classes("w-full max-w-xl"):
            subtitulo(f"Planes de {profesor['nombre']}")
            if profesor["contacto"]:
                ui.label(profesor["contacto"])
            propios = [p for p in planes if p["entrenador_id"] == profesor["id"]]
            tabla(
                [("nombre", "Plan"), ("horario", "Horario"), ("descripcion", "Descripción")],
                propios, "Este entrenador aún no tiene planes publicados.",
            )
            ui.button("Cerrar", on_click=dialogo.close).props("flat")
        dialogo.open()

    def nuevo_plan(profesores):
        with ui.dialog() as dialogo, ui.card().classes("w-full max-w-xl"):
            subtitulo("Nuevo plan personal")
            entrenador = selector("Entrenador", profesores)
            nombre = ui.input("Nombre", placeholder="Fuerza desde cero").classes("w-full")
            horario = ui.input("Horario", placeholder="Lunes y miércoles, 18:00–19:00").classes("w-full")
            descripcion = ui.textarea("Descripción").classes("w-full")

            def cerrar():
                dialogo.close()
                oferta.refresh()

            ui.button("Guardar plan", on_click=lambda: ejecutar(
                lambda: catalogo.guardar_plan(
                    entrenador.value, nombre.value, horario.value, descripcion.value
                ), cerrar,
            ))
            ui.button("Cancelar", on_click=dialogo.close).props("flat")
        dialogo.open()

    with ui.tabs().classes("w-full") as pestanas:
        planes_tab = ui.tab("Entrenadores y planes")
        asistente_tab = ui.tab("Asistente de rutinas")
    with ui.tab_panels(pestanas, value=planes_tab).classes("w-full"):
        with ui.tab_panel(planes_tab):
            oferta()
        with ui.tab_panel(asistente_tab):
            asistente_rutinas()


def asistente_rutinas():
    subtitulo("Simulador de entrenamiento")
    ui.label("Elige tus preferencias para generar una semana completa de entrenamiento.")
    with ui.row().classes("w-full items-start"):
        objetivo = ui.select(list(RUTINAS), value=next(iter(RUTINAS)), label="Objetivo").classes("w-64")
        nivel = ui.select(
            ["Principiante", "Intermedio"], value="Principiante", label="Experiencia"
        ).classes("w-40")
        dias = ui.select([2, 3, 4], value=3, label="Entrenamientos por semana").classes("w-48")
        minutos = ui.select([25, 30, 45, 60], value=45, label="Minutos por sesión").classes("w-36")
        lugar = ui.select(["Gimnasio", "Casa"], value="Gimnasio", label="Dónde entrenas").classes("w-36")
    resultado = ui.column().classes("w-full")

    async def generar():
        boton.disable()
        resultado.clear()
        with resultado:
            with ui.row().classes("items-center"):
                ui.spinner(size="sm")
                ui.label("Preparando la tabla…")
        configuracion = (objetivo.value, nivel.value, dias.value, minutos.value, lugar.value)
        try:
            await asyncio.sleep(.5)
            filas = generar_rutina(*configuracion)
            resultado.clear()
            with resultado:
                subtitulo(f"Semana · {configuracion[0]}")
                ui.label(
                    f"{configuracion[2]} entrenamientos · {configuracion[1]} · "
                    f"{configuracion[3]} min por sesión · {configuracion[4]}"
                )
                with ui.element("section").classes("gym-rejilla"):
                    for dia in filas:
                        with ui.card().classes("w-full"):
                            subtitulo(dia["dia"])
                            if dia["descanso"]:
                                ui.label("Descanso y recuperación").classes("font-semibold text-orange-4")
                                ui.label("Paseo suave o movilidad, si apetece.")
                                continue
                            for ejercicio in dia["ejercicios"]:
                                with ui.row().classes("w-full items-center justify-between"):
                                    ui.label(ejercicio["nombre"]).classes("font-semibold")
                                    ui.label(ejercicio["dosis"]).classes("text-sm text-grey-4")
        finally:
            boton.enable()

    boton = ui.button("Generar semana", icon="auto_awesome", on_click=generar)


def vista_nutricion():
    ui.label("Nutrición").classes("gym-titulo")
    ui.label("Ideas de menú orientativas para adultos. El generador usa plantillas locales.")
    with ui.element("section").classes("gym-rejilla"):
        for titulo, platos in MENUS.items():
            with ui.card().classes("w-full"):
                subtitulo(titulo)
                for momento, plato in zip(("Desayuno", "Comida", "Cena"), platos):
                    ui.label(f"{momento} · {plato}")

    subtitulo("Nuevo menú semanal orientativo")
    with ui.row().classes("w-full items-start"):
        nombre = ui.input("Nombre (opcional)")
        peso = ui.number("Peso (kg, opcional)", min=1)
        altura = ui.number("Altura (cm, opcional)", min=1)
        objetivo = ui.select(list(MENUS), value=next(iter(MENUS)), label="Objetivo").classes("w-64")
        estilo = ui.select(["Omnívoro", "Vegetal"], value="Omnívoro", label="Preferencia").classes("w-40")
        comidas = ui.select([3, 4], value=3, label="Comidas al día").classes("w-36")
    ui.label(
        "Objetivo, preferencia y comidas al día adaptan la propuesta. Peso y altura "
        "solo aparecen en el perfil; no se usan para prescribir raciones ni calorías."
    ).classes(
        "text-sm text-grey-4"
    )
    resultado = ui.column().classes("w-full")

    async def generar():
        if any(valor is not None and valor <= 0 for valor in (peso.value, altura.value)):
            ui.notify("Indica un peso y una altura positivos.", type="negative")
            return
        nombre_menu = (nombre.value or "").strip()
        perfil = [nombre_menu] if nombre_menu else []
        if peso.value is not None:
            perfil.append(f"{peso.value:g} kg")
        if altura.value is not None:
            perfil.append(f"{altura.value:g} cm")
        meta, preferencia, cantidad = objetivo.value, estilo.value, comidas.value
        boton.disable()
        resultado.clear()
        with resultado:
            with ui.row().classes("items-center"):
                ui.spinner(size="sm")
                ui.label("Preparando la propuesta…")
        try:
            await asyncio.sleep(.6)
            filas = generar_menu(meta, preferencia, cantidad)
            resultado.clear()
            with resultado:
                subtitulo(f"Plan semanal · {meta} · {preferencia}")
                if perfil:
                    ui.label(" · ".join(perfil))
                columnas = [("dia", "Día"), ("desayuno", "Desayuno"), ("comida", "Comida")]
                if cantidad == 4:
                    columnas.append(("merienda", "Merienda"))
                columnas.append(("cena", "Cena"))
                tabla(columnas, filas)
        finally:
            boton.enable()

    boton = ui.button("Generar propuesta", icon="restaurant_menu", on_click=generar)