from datetime import timedelta
from uuid import uuid4

from nicegui import ui

from interfaz.inicio_detalles import indicadores_recepcion, panel_aforo
from interfaz.imagenes import subir_imagen, url_imagen

from servicios.gimnasio import (
    ConfirmarCuota, DIAS_SIN_VISITAS, ReglaGimnasio, ahora,
)


def tabla(campos, filas, vacio="No hay registros para mostrar."):
    if not filas:
        ui.label(vacio).classes("text-grey-4")
        return
    filas = [{**fila, "clave_fila": i} for i, fila in enumerate(filas)]
    columnas = [
        {"name": clave, "field": clave, "label": etiqueta, "align": "left"}
        for clave, etiqueta in campos
    ]
    ui.table(columns=columnas, rows=filas, row_key="clave_fila", pagination=10).classes("w-full")


def ejecutar(operacion, refrescar=None, mensaje="Cambios guardados."):
    try:
        resultado = operacion()
    except ReglaGimnasio as error:
        ui.notify(str(error), type="negative")
        return
    ui.notify(mensaje, type="positive")
    if refrescar:
        refrescar()
    return resultado


def confirmar(texto, operacion):
    with ui.dialog() as dialogo, ui.card():
        ui.label(texto)
        with ui.row():
            ui.button("Cancelar", on_click=dialogo.close).props("flat")

            def aceptar():
                dialogo.close()
                operacion()

            ui.button("Confirmar", on_click=aceptar)
    dialogo.open()


def selector(etiqueta, filas, texto="nombre"):
    return ui.select(
        {fila["id"]: fila[texto] for fila in filas},
        label=etiqueta, with_input=True,
    ).classes("min-w-52")


def selector_socio(gimnasio, activos=False):
    return ui.select(
        {s["id"]: f"{s['numero']} · {s['nombre']}"
         for s in gimnasio.socios() if s["activo"] or not activos},
        label="Buscar socio por nombre o número", with_input=True, clearable=True,
    ).classes("w-full max-w-md")


def fecha(etiqueta, valor):
    return ui.input(etiqueta, value=valor.isoformat()).props("type=date stack-label")


def subtitulo(texto):
    ui.label(texto).classes("text-xl font-bold")


def vista_inicio(gimnasio):
    with ui.column().classes("gym-portada"):
        ui.label("Recepción").classes("gym-titulo")
        ui.label("Consulta la cuota del socio y registra su entrada.")

    actualizar_indicadores = indicadores_recepcion(gimnasio)
    refrescar_aforo = panel_aforo(gimnasio, actualizar_indicadores)

    with ui.card().classes("w-full max-w-xl"):
        subtitulo("Registrar entrada")
        socio = selector_socio(gimnasio)
        detalle = ui.column().classes("w-full")

    def mostrar():
        detalle.clear()
        if socio.value is None:
            with detalle:
                ui.label("Selecciona a un socio para consultar su estado.")
            return

        socio_id = socio.value
        ficha = next((s for s in gimnasio.socios() if s["id"] == socio_id), None)
        if ficha is None:
            return

        solicitud = uuid4().hex
        estado, hasta = gimnasio.estado_cuota(socio_id)

        def registrar(confirmada=False):
            boton.disable()
            try:
                guardada = gimnasio.entrada(socio_id, solicitud, confirmada)
            except ConfirmarCuota as aviso:
                with ui.dialog() as dialogo, ui.card():
                    ui.label(f"{aviso}. ¿Registrar la entrada?")

                    def cancelar():
                        dialogo.close()
                        boton.enable()

                    def aceptar():
                        dialogo.close()
                        registrar(True)

                    with ui.row():
                        ui.button("Cancelar", on_click=cancelar).props("flat")
                        ui.button("Confirmar entrada", on_click=aceptar)
                dialogo.props("persistent")
                dialogo.open()
                return
            except ReglaGimnasio as error:
                ui.notify(str(error), type="negative")
                return

            actualizar_indicadores()
            refrescar_aforo(forzar_grafico=True)
            ui.notify("Entrada registrada." if guardada else "Entrada ya registrada.")

        with detalle:
            ui.label(f"{ficha['nombre']} · {'Activo' if ficha['activo'] else 'Inactivo'}")
            ui.label(f"{estado} hasta el {hasta:%d/%m/%Y}." if hasta else estado)
            ui.button(
                "Ver ficha",
                on_click=lambda: ui.navigate.to(f"/socios/{socio_id}"),
            ).props("outline no-caps")
            boton = ui.button("Registrar entrada", icon="login", on_click=lambda: registrar())
            if not ficha["activo"]:
                boton.disable()
                ui.label("El socio está de baja y su entrada está bloqueada.")

    socio.on_value_change(lambda _: mostrar())
    mostrar()


def vista_entrenadores(gimnasio):
    ui.label("Entrenadores").classes("gym-titulo")

    @ui.refreshable
    def contenido():
        filas = gimnasio.entrenadores()
        entrenador = selector("Entrenador para editar", filas)
        with ui.row().classes("items-center"):
            nombre = ui.input("Nombre")
            especialidad = ui.input("Especialidad")
            ui.button(
                "Añadir entrenador",
                on_click=lambda: ejecutar(
                    lambda: gimnasio.guardar_entrenador(nombre.value, especialidad.value),
                    contenido.refresh,
                ),
            )

            def editar():
                if entrenador.value is None:
                    ui.notify("Selecciona un entrenador.", type="warning")
                    return
                ejecutar(
                    lambda: gimnasio.guardar_entrenador(
                        nombre.value, especialidad.value, entrenador.value
                    ),
                    contenido.refresh,
                )

            ui.button("Guardar edición", on_click=editar).props("outline")

        def cargar():
            fila = next((f for f in filas if f["id"] == entrenador.value), None)
            if fila:
                nombre.value, especialidad.value = fila["nombre"], fila["especialidad"]

        entrenador.on_value_change(lambda _: cargar())
        tabla([("nombre", "Nombre"), ("especialidad", "Especialidad")], filas)

    contenido()


def vista_rutinas(gimnasio):
    ui.label("Rutinas de entrenamiento").classes("gym-titulo")
    with ui.card().classes("w-full"):
        socio = selector_socio(gimnasio, activos=True)
        entrenador = selector("Entrenador", [e for e in gimnasio.entrenadores() if e["activo"]])
        objetivo = ui.input("Objetivo").classes("w-full")
        ejercicios = ui.textarea(
            "Ejercicios, series y repeticiones",
            placeholder="Sentadilla · 3 series de 10\nRemo · 3 series de 12",
        ).classes("w-full")
        ui.button(
            "Asignar rutina",
            on_click=lambda: ejecutar(
                lambda: gimnasio.asignar_rutina(
                    socio.value, entrenador.value, objetivo.value, ejercicios.value
                ),
                listado.refresh,
            ),
        )

    @ui.refreshable
    def listado():
        tabla(
            [("socio", "Socio"), ("entrenador", "Entrenador"),
             ("objetivo", "Objetivo"), ("ejercicios", "Ejercicios")],
            gimnasio.rutinas(), "Todavía no hay rutinas asignadas.",
        )

    listado()


def formulario_sesion(gimnasio, refrescar, sesion=None):
    sesion = sesion or {}
    with ui.dialog() as dialogo, ui.card().classes("w-full max-w-lg"):
        subtitulo("Editar sesión" if sesion else "Nueva sesión")
        actividad = selector("Actividad", gimnasio.actividades())
        entrenador = selector("Entrenador", gimnasio.entrenadores())
        actividad.value = sesion.get("actividad_id")
        entrenador.value = sesion.get("entrenador_id")
        inicio = ui.input("Inicio", value=sesion.get("inicio", "")).props(
            "type=datetime-local stack-label"
        )
        fin = ui.input("Fin", value=sesion.get("fin", "")).props(
            "type=datetime-local stack-label"
        )
        sala = ui.input("Sala", value=sesion.get("sala", ""))
        aforo = ui.number("Aforo", value=sesion.get("aforo"), min=1, step=1)

        def cerrar():
            dialogo.close()
            refrescar()

        with ui.row():
            ui.button("Cancelar", on_click=dialogo.close).props("flat")
            ui.button(
                "Guardar sesión",
                on_click=lambda: ejecutar(
                    lambda: gimnasio.guardar_sesion(
                        actividad.value, entrenador.value, inicio.value,
                        fin.value, sala.value, aforo.value, sesion.get("id"),
                    ),
                    cerrar,
                ),
            )
    dialogo.open()


def gestionar_sesion(gimnasio, sesion, actualizar_agenda, solo_asistencia=False):
    sesion_id = sesion["id"]
    with ui.dialog() as dialogo, ui.card().classes("w-full max-w-3xl"):
        subtitulo(f"{sesion['actividad']} · {sesion['inicio'].replace('T', ' ')}")
        estado = ui.label()

        def refrescar():
            registros.refresh()
            actualizar_agenda()

        if not solo_asistencia:
            socio = selector_socio(gimnasio, activos=True)

            def reservar():
                try:
                    resultado = gimnasio.reservar(sesion_id, socio.value)
                except ReglaGimnasio as error:
                    ui.notify(str(error), type="negative")
                    return
                ui.notify(f"Reserva · {resultado}")
                refrescar()

            ui.button("Reservar plaza", on_click=reservar)

        @ui.refreshable
        def registros():
            reservas = gimnasio.reservas(sesion_id)
            confirmadas = sum(r["estado"] == "Confirmada" for r in reservas)
            estado.set_text(f"{confirmadas}/{sesion['aforo']} plazas ocupadas")
            if not reservas:
                ui.label("Esta sesión aún no tiene reservas.")

            for reserva in reservas:
                with ui.row().classes("w-full items-center justify-between"):
                    asistencia = {None: "Por marcar", 0: "No asistió", 1: "Asistió"}
                    texto = f"{reserva['numero']} · {reserva['nombre']} · {reserva['estado']}"
                    if reserva["estado"] == "Confirmada":
                        texto += f" · {asistencia[reserva['asistencia']]}"
                    ui.label(texto)
                    reserva_id = reserva["id"]
                    if solo_asistencia and reserva["estado"] == "Confirmada":
                        with ui.row():
                            ui.button("Asistió", on_click=lambda rid=reserva_id: ejecutar(
                                lambda: gimnasio.marcar_asistencia(rid, True), refrescar
                            )).props("outline")
                            ui.button("No asistió", on_click=lambda rid=reserva_id: ejecutar(
                                lambda: gimnasio.marcar_asistencia(rid, False), refrescar
                            )).props("flat")
                    elif not solo_asistencia and reserva["estado"] != "Cancelada":
                        ui.button("Cancelar reserva", on_click=lambda rid=reserva_id: confirmar(
                            "¿Cancelar la reserva seleccionada?",
                            lambda: ejecutar(lambda: gimnasio.cancelar(rid), refrescar),
                        )).props("flat")

        registros()
        with ui.row():
            if solo_asistencia:
                ui.button("Cerrar asistencia", on_click=lambda: confirmar(
                    "¿Cerrar la asistencia de esta sesión?",
                    lambda: ejecutar(
                        lambda: gimnasio.cerrar_asistencia(sesion_id),
                        lambda: (dialogo.close(), actualizar_agenda()),
                    ),
                ))
            ui.button("Volver", on_click=dialogo.close).props("flat")
    dialogo.open()


def vista_agenda(gimnasio, solo_asistencia=False):
    ui.label("Asistencia" if solo_asistencia else "Agenda de clases").classes("gym-titulo")
    hoy = gimnasio.ahora().date()
    if not solo_asistencia:
        with ui.row().classes("items-center"):
            actividad = ui.input("Nueva actividad")
            ui.button("Crear actividad", on_click=lambda: ejecutar(
                lambda: gimnasio.crear_actividad(actividad.value),
                lambda: actividad.set_value(""),
            ))
            ui.button("Nueva sesión", icon="add", on_click=lambda: formulario_sesion(
                gimnasio, agenda.refresh
            ))
    orden_sesiones = None
    estados_sesiones = {}
    with ui.row().classes("items-center"):
        desde = fecha("Desde", hoy - timedelta(days=6) if solo_asistencia else hoy)
        hasta = fecha("Hasta", hoy if solo_asistencia else hoy + timedelta(days=6))
        if solo_asistencia:
            orden_sesiones = ui.select(
                {"recientes": "Más recientes primero", "antiguas": "Más antiguas primero"},
                value="recientes",
                label="Orden",
            ).classes("min-w-52")
            orden_sesiones.on_value_change(lambda _: agenda.refresh())

        def ir_a_hoy():
            hoy_simulado = gimnasio.ahora().date()
            desde.set_value(
                (hoy_simulado - timedelta(days=6) if solo_asistencia else hoy_simulado).isoformat()
            )
            hasta.set_value(
                hoy_simulado.isoformat()
                if solo_asistencia else (hoy_simulado + timedelta(days=6)).isoformat()
            )
            agenda.refresh()

        ui.button("Hoy simulado", on_click=ir_a_hoy).props("outline")

        def aplicar_fechas():
            agenda.refresh()

        ui.button("Aplicar fechas", on_click=aplicar_fechas).props("outline")

    @ui.refreshable
    def agenda():
        estados_sesiones.clear()
        try:
            sesiones = gimnasio.sesiones(
                desde.value,
                hasta.value,
                recientes_primero=(
                    orden_sesiones is not None
                    and orden_sesiones.value == "recientes"
                ),
            )
        except ReglaGimnasio as error:
            ui.label(str(error))
            return
        if not sesiones:
            ui.label("No hay sesiones en estas fechas.")
        dia_actual = None
        for sesion in sesiones:
            dia = sesion["inicio"][:10]
            if dia != dia_actual:
                subtitulo(dia)
                dia_actual = dia
            with ui.card().classes("w-full"):
                ui.label(sesion["actividad"]).classes("font-bold text-lg")
                ui.label(
                    f"{sesion['inicio'][11:16]}–{sesion['fin'][11:16]} · "
                    f"{sesion['entrenador']} · {sesion['sala']} · "
                    f"{sesion['ocupadas']}/{sesion['aforo']} plazas ocupadas"
                )
                estados_sesiones[sesion["id"]] = ui.label(
                    gimnasio.estado_sesion(sesion)
                ).classes("text-grey-4")
                with ui.row():
                    if not solo_asistencia:
                        ui.button("Editar sesión", on_click=lambda s=sesion: formulario_sesion(
                            gimnasio, agenda.refresh, s
                        )).props("outline")
                    ui.button(
                        "Ver asistencia" if solo_asistencia else "Gestionar reservas",
                        on_click=lambda s=sesion: gestionar_sesion(
                            gimnasio, s, agenda.refresh, solo_asistencia
                        ),
                    )
    def actualizar_estados():
        if not estados_sesiones:
            return
        try:
            sesiones = gimnasio.sesiones(
                desde.value,
                hasta.value,
                recientes_primero=(
                    orden_sesiones is not None
                    and orden_sesiones.value == "recientes"
                ),
            )
        except ReglaGimnasio:
            return
        for sesion in sesiones:
            etiqueta = estados_sesiones.get(sesion["id"])
            if etiqueta is not None:
                etiqueta.set_text(gimnasio.estado_sesion(sesion))

    ui.timer(1.0, actualizar_estados)
    agenda()


def vista_ficha(gimnasio, servicio_socios, archivos, socio_id):
    socio = next((s for s in servicio_socios.listar_socios() if s.id == socio_id), None)
    if socio is None:
        ui.label("No se ha encontrado la ficha del socio.")
        return
    ui.button(
        "Volver a Socios y cuotas",
        on_click=lambda: ui.navigate.to("/socios"),
    ).props("outline no-caps")
    @ui.refreshable
    def perfil():
        with ui.row().classes("items-center gap-5"):
            imagen = archivos.foto_socio(socio_id)
            if imagen:
                ui.image(url_imagen(imagen)).classes("w-24 h-24 rounded-full").props("fit=cover")
            else:
                iniciales = "".join(palabra[0].upper() for palabra in socio.nombre.split()[:2])
                with ui.avatar(size="6rem", color="primary", text_color="black"):
                    ui.label(iniciales)
            with ui.column().classes("gap-1"):
                ui.label(socio.nombre).classes("gym-titulo")

                def guardar_foto(imagen):
                    archivos.guardar_foto(socio_id, imagen)
                    ui.notify("Foto de perfil actualizada.", type="positive")
                    perfil.refresh()

                subir_imagen("Subir foto de perfil", guardar_foto)

    perfil()
    ui.label(
        f"N.º {socio.numero} · {'Activo' if socio.activo else 'Inactivo'} · "
        f"{socio.contacto} · Alta {socio.fecha_alta:%d/%m/%Y}"
    )
    ui.label(
        f"Suscripción hasta el {socio.fin_suscripcion:%d/%m/%Y}"
        if socio.fin_suscripcion else "Sin suscripción registrada."
    )
    estado, _ = gimnasio.estado_cuota(socio_id)
    ui.label(estado)
    subtitulo("Cuotas")
    tabla(
        [("importe", "Importe"), ("pago", "Fecha de pago"), ("desde", "Desde"), ("hasta", "Hasta")],
        [
            {"importe": f"{c.importe_centimos // 100},{c.importe_centimos % 100:02d} €",
             "pago": str(c.fecha_pago), "desde": str(c.inicio_periodo), "hasta": str(c.fin_periodo)}
            for c in servicio_socios.listar_cuotas_de_socio(socio_id)
        ],
    )
    subtitulo("Entrenadores y rutinas asignadas")
    tabla(
        [("entrenador", "Entrenador responsable"), ("objetivo", "Objetivo"), ("ejercicios", "Ejercicios")],
        gimnasio.rutinas(socio_id),
    )
    subtitulo("Próximas reservas")
    tabla(
        [("actividad", "Actividad"), ("inicio", "Fecha y hora"), ("sala", "Sala"), ("estado", "Estado")],
        gimnasio.proximas_reservas(socio_id),
    )
    subtitulo("Entradas al gimnasio")
    hoy = gimnasio.ahora().date()
    with ui.row().classes("items-center"):
        desde = fecha("Desde", hoy - timedelta(days=30))
        hasta = fecha("Hasta", hoy)
        ui.button("Filtrar entradas", on_click=lambda: visitas.refresh())

    @ui.refreshable
    def visitas():
        try:
            filas = gimnasio.entradas(desde.value, hasta.value, socio_id)
        except ReglaGimnasio as error:
            ui.label(str(error))
            return
        tabla([("fecha_hora", "Fecha y hora")], filas, "No hay entradas en el periodo elegido.")

    visitas()


def vista_avisos(servicio_socios, gimnasio):
    ui.label("Avisos de cuota").classes("gym-titulo")

    @ui.refreshable
    def avisos():
        tabla(
            [("numero", "N.º de socio"), ("nombre", "Socio"), ("motivo", "Aviso")],
            servicio_socios.listar_avisos_cuotas(gimnasio.ahora().date()),
            "No hay cuotas que requieran atención.",
        )

    ui.button("Actualizar", icon="refresh", on_click=avisos.refresh)
    avisos()


def crear_mejora(gimnasio, actividad, refrescar):
    with ui.dialog() as dialogo, ui.card().classes("w-full max-w-lg"):
        subtitulo(f"Mejora · {actividad['actividad']}")
        descripcion = ui.textarea("Descripción").classes("w-full")
        responsable = ui.input("Responsable")
        fecha_prevista = fecha("Fecha prevista", ahora().date())

        def cerrar():
            dialogo.close()
            refrescar()

        ui.button("Guardar mejora", on_click=lambda: ejecutar(
            lambda: gimnasio.crear_mejora(
                actividad["id"], descripcion.value, responsable.value, fecha_prevista.value
            ),
            cerrar,
        ))
        ui.button("Cancelar", on_click=dialogo.close).props("flat")
    dialogo.open()


def vista_informes(gimnasio):
    ui.label("Informes y mejoras").classes("gym-titulo")
    hoy = ahora().date()
    with ui.row().classes("items-center"):
        desde = fecha("Desde", hoy - timedelta(days=29))
        hasta = fecha("Hasta", hoy)
        ui.button("Aplicar fechas", on_click=lambda: informe.refresh())

    @ui.refreshable
    def listado_mejoras():
        subtitulo("Seguimiento de mejoras")
        mejoras = gimnasio.mejoras()
        if not mejoras:
            ui.label("Crea una mejora desde un aviso de ocupación.")
        for mejora in mejoras:
            with ui.card().classes("w-full"):
                ui.label(f"{mejora['actividad']} · {mejora['estado']}").classes("font-bold")
                ui.label(mejora["descripcion"])
                ui.label(f"{mejora['responsable']} · {mejora['fecha']}")
                if mejora["estado"] == "Pendiente":
                    ui.button("Iniciar con el periodo seleccionado arriba", on_click=lambda m=mejora: confirmar(
                        "¿Guardar este intervalo como referencia de la mejora?",
                        lambda: ejecutar(
                            lambda: gimnasio.iniciar_mejora(m["id"], desde.value, hasta.value),
                            listado_mejoras.refresh,
                        ),
                    ))
                else:
                    ui.label(
                        f"Referencia {mejora['referencia_desde']} a {mejora['referencia_hasta']} · "
                        f"{mejora['ocupacion_base']:.1f} % · {mejora['sesiones_base']} sesiones"
                    )

                    def comparar(m=mejora):
                        try:
                            resultado = gimnasio.comparar_mejora(m, desde.value, hasta.value)
                        except ReglaGimnasio as error:
                            ui.notify(str(error), type="negative")
                            return
                        with ui.dialog() as comparativa, ui.card():
                            subtitulo("Comparación de ocupación")
                            tabla(
                                [("periodo", "Periodo"), ("ocupacion", "Ocupación"), ("sesiones", "Sesiones")],
                                [
                                    {"periodo": f"{m['referencia_desde']} a {m['referencia_hasta']}",
                                     "ocupacion": f"{m['ocupacion_base']:.1f} %", "sesiones": m["sesiones_base"]},
                                    {"periodo": f"{desde.value} a {hasta.value}",
                                     "ocupacion": f"{resultado['porcentaje']:.1f} %", "sesiones": resultado["sesiones"]},
                                ],
                            )
                            ui.button("Cerrar", on_click=comparativa.close)
                        comparativa.open()

                    ui.button("Comparar con el periodo seleccionado arriba", on_click=comparar)
                    if mejora["estado"] == "En marcha":
                        ui.button("Completar mejora", on_click=lambda m=mejora: confirmar(
                            "¿Marcar esta mejora como completada?",
                            lambda: ejecutar(lambda: gimnasio.completar_mejora(m["id"]), listado_mejoras.refresh),
                        )).props("outline")

    @ui.refreshable
    def informe():
        try:
            filas = gimnasio.informe(desde.value, hasta.value)
            visitas = gimnasio.visitas_por_horario(desde.value, hasta.value)
        except ReglaGimnasio as error:
            ui.label(str(error))
            return
        subtitulo("Ocupación de actividades")
        for fila in filas:
            valor = fila["porcentaje"]
            fila["ocupacion"] = f"{valor:.1f} %" if valor is not None else "—"
        tabla(
            [("actividad", "Actividad"), ("sesiones", "Sesiones evaluadas"),
             ("plazas", "Plazas"), ("asistentes", "Asistentes"),
             ("espera", "Solicitudes en espera"), ("ocupacion", "Ocupación"),
             ("aviso", "Estado")], filas,
        )
        for fila in filas:
            if fila["aviso"] in {"Baja ocupación", "Alta ocupación"}:
                ui.button(
                    f"Crear mejora · {fila['actividad']}",
                    on_click=lambda f=fila: crear_mejora(gimnasio, f, listado_mejoras.refresh),
                )
        subtitulo("Visitas por día y hora")
        tabla([("dia", "Día"), ("hora", "Hora"), ("visitas", "Visitas")], visitas)
        subtitulo(f"Socios activos con {DIAS_SIN_VISITAS} días o más sin visitas")
        sin_visitas = gimnasio.sin_visitas()
        if not sin_visitas:
            ui.label("No hay socios que cumplan este criterio.")
        for socio in sin_visitas:
            ultima = socio["ultima_visita"] or f"Nunca ha venido · Alta {socio['fecha_alta']}"
            with ui.row().classes("items-center"):
                ui.label(f"{socio['numero']} · {socio['nombre']} · {ultima}")
                ui.button(
                    "Ver ficha",
                    on_click=lambda id=socio["id"]: ui.navigate.to(f"/socios/{id}"),
                ).props("outline no-caps")

    informe()
    listado_mejoras()


def vista_equipamiento(gimnasio):
    ui.label("Equipamiento").classes("gym-titulo")
    with ui.card().classes("w-full"):
        equipo = ui.input("Equipo")
        ubicacion = ui.input("Ubicación")
        descripcion = ui.textarea("Descripción").classes("w-full")
        ui.button("Registrar incidencia", on_click=lambda: ejecutar(
            lambda: gimnasio.crear_incidencia(equipo.value, ubicacion.value, descripcion.value),
            listado.refresh,
        ))
    abiertas = ui.switch("Solo incidencias abiertas", value=True)

    @ui.refreshable
    def listado():
        filas = gimnasio.incidencias(abiertas.value)
        if not filas:
            ui.label("No hay incidencias que coincidan con el filtro.")
        for fila in filas:
            with ui.card().classes("w-full"):
                ui.label(f"{fila['equipo']} · {fila['ubicacion']} · {fila['estado']}").classes("font-bold")
                ui.label(fila["descripcion"])
                ui.label(f"Registro {fila['fecha'][:10]}")
                if fila["fecha_resolucion"]:
                    ui.label(f"Resuelta el {fila['fecha_resolucion'][:10]}")
                else:
                    with ui.row():
                        if fila["estado"] == "Pendiente":
                            ui.button("En reparación", on_click=lambda f=fila: ejecutar(
                                lambda: gimnasio.actualizar_incidencia(f["id"], "En reparación"),
                                listado.refresh,
                            )).props("outline")
                        ui.button("Marcar como resuelta", on_click=lambda f=fila: confirmar(
                            "¿Marcar la incidencia como resuelta?",
                            lambda: ejecutar(
                                lambda: gimnasio.actualizar_incidencia(f["id"], "Resuelta"),
                                listado.refresh,
                            ),
                        ))

    abiertas.on_value_change(lambda _: listado.refresh())
    listado()