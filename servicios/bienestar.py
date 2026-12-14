from datetime import timedelta

from servicios.gimnasio import DIAS_VENCIMIENTO, ReglaGimnasio, ahora, requerido


class CatalogoEntrenamiento:
    def __init__(self, repositorio):
        self.repo = repositorio

    def inicializar(self):
        with self.repo.escritura() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS perfiles_profesores (
                    entrenador_id INTEGER PRIMARY KEY REFERENCES entrenadores(id),
                    contacto TEXT NOT NULL, clases TEXT NOT NULL, horario TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS planes_personales (
                    id INTEGER PRIMARY KEY, entrenador_id INTEGER NOT NULL REFERENCES entrenadores(id),
                    nombre TEXT NOT NULL, horario TEXT NOT NULL, descripcion TEXT NOT NULL
                )
            """)

    def cargar_ejemplos(self):
        ejemplos = (
            ("Laura Vega", "Fuerza y movilidad", "Pilates, GAP", "Lunes y miércoles, tardes",
             "Fuerza inicial", "Lunes y miércoles, 18:00–19:00", "Técnica y progresión de cuerpo completo."),
            ("Diego Ríos", "Acondicionamiento", "Ciclo, Boxeo", "Martes y jueves, mañanas",
             "Condición física", "Martes y jueves, 10:00–11:00", "Trabajo de resistencia y fuerza general."),
            ("Nora Martín", "Entrenamiento funcional", "Body Pump, Body Balance", "Viernes, tardes",
             "Tren inferior", "Viernes, 17:00–18:00", "Ejercicios de fuerza para piernas y glúteos."),
        )
        with self.repo.escritura() as db:
            if db.execute("SELECT 1 FROM planes_personales LIMIT 1").fetchone():
                raise ReglaGimnasio("Ya hay planes publicados en el catálogo.")
            for nombre, especialidad, clases, horario, plan, franja, descripcion in ejemplos:
                identificador = db.execute(
                    "INSERT INTO entrenadores(nombre,especialidad) VALUES (?,?)",
                    (f"{nombre} (ejemplo)", especialidad),
                ).lastrowid
                db.execute(
                    "INSERT INTO perfiles_profesores VALUES (?,?,?,?)",
                    (identificador, "", clases, horario),
                )
                db.execute(
                    "INSERT INTO planes_personales(entrenador_id,nombre,horario,descripcion) VALUES (?,?,?,?)",
                    (identificador, plan, franja, descripcion),
                )

    def profesores(self):
        return self.repo.consultar("""
            SELECT e.*, COALESCE(p.contacto,'') AS contacto,
                   COALESCE(p.clases,'') AS clases, COALESCE(p.horario,'') AS horario,
                   (SELECT GROUP_CONCAT(DISTINCT a.nombre)
                    FROM sesiones s JOIN actividades a ON s.actividad_id=a.id
                    WHERE s.entrenador_id=e.id) AS clases_agendadas
            FROM entrenadores e LEFT JOIN perfiles_profesores p ON e.id=p.entrenador_id
            ORDER BY e.nombre
        """)

    def planes(self):
        return self.repo.consultar("""
            SELECT p.*, e.nombre AS entrenador, e.especialidad FROM planes_personales p
            JOIN entrenadores e ON p.entrenador_id=e.id WHERE e.activo=1
            ORDER BY e.nombre, p.nombre
        """)

    @staticmethod
    def _comprobar_entrenador(db, identificador):
        if not db.execute("SELECT 1 FROM entrenadores WHERE id=?", (identificador,)).fetchone():
            raise ReglaGimnasio("Selecciona un profesor registrado.")

    def guardar_perfil(self, identificador, contacto, clases, horario):
        with self.repo.escritura() as db:
            self._comprobar_entrenador(db, identificador)
            db.execute("""
                INSERT INTO perfiles_profesores VALUES (?,?,?,?)
                ON CONFLICT(entrenador_id) DO UPDATE SET
                    contacto=excluded.contacto, clases=excluded.clases, horario=excluded.horario
            """, (identificador, (contacto or "").strip(), (clases or "").strip(), (horario or "").strip()))

    def guardar_plan(self, identificador, nombre, horario, descripcion):
        datos = (requerido(nombre, "Plan"), requerido(horario, "Horario"),
                 requerido(descripcion, "Descripción"))
        with self.repo.escritura() as db:
            self._comprobar_entrenador(db, identificador)
            db.execute(
                "INSERT INTO planes_personales(entrenador_id,nombre,horario,descripcion) VALUES (?,?,?,?)",
                (identificador, *datos),
            )


def detalles_inicio(gimnasio):
    hoy = ahora().date()
    activos = [s for s in gimnasio.socios() if s["activo"]]
    cuotas = gimnasio.repo.consultar(
        "SELECT socio_id,inicio_periodo,fin_periodo FROM cuotas ORDER BY inicio_periodo"
    )
    por_socio = {}
    for cuota in cuotas:
        por_socio.setdefault(cuota["socio_id"], []).append(cuota)
    por_vencer = []
    for socio in activos:
        _, fin = gimnasio._cobertura(por_socio.get(socio["id"], ()), hoy)
        if fin is not None and fin <= hoy + timedelta(days=DIAS_VENCIMIENTO):
            por_vencer.append({**socio, "vence": fin.strftime("%d/%m/%Y")})
    dia = hoy.isoformat()
    entradas = gimnasio.entradas(dia, dia)
    socios_por_numero = {s["numero"]: s["id"] for s in gimnasio.socios()}
    for entrada in entradas:
        entrada["socio_id"] = socios_por_numero.get(entrada["numero"])
    return activos, entradas, por_vencer, gimnasio.sesiones(dia, dia)


MENUS = {
    "Equilibrado": (
        "Yogur natural, avena y fruta",
        "Garbanzos con arroz integral y verduras",
        "Tortilla de patata y ensalada",
    ),
    "Ganar masa muscular": (
        "Tostadas integrales con huevo y fruta",
        "Arroz con pollo, verduras y yogur",
        "Pasta integral con lentejas y tomate",
    ),
    "Mejorar hábitos y perder peso": (
        "Yogur natural, manzana y avena",
        "Ensalada de lentejas, pimiento y huevo",
        "Merluza con patata y verduras al horno",
    ),
}

MENUS_VEGETALES = {
    "Equilibrado": ("Avena con bebida de soja y fruta", "Garbanzos con arroz integral y verduras",
                  "Tofu con patata y ensalada"),
    "Ganar masa muscular": ("Tostadas con hummus y fruta", "Arroz con tofu, brócoli y edamame",
                            "Pasta integral con lentejas y tomate"),
    "Mejorar hábitos y perder peso": ("Yogur de soja, manzana y avena",
                                      "Ensalada de lentejas, pimiento y arroz integral",
                                      "Alubias con patata y verduras al horno"),
}
VARIANTES = {
    ("Equilibrado", "Omnívoro"): (
        ("Tostada con tomate y queso fresco", "Arroz con verduras y pollo", "Crema de calabaza y tortilla"),
        ("Porridge con pera", "Pasta con verduras y alubias", "Merluza con patatas y ensalada"),
    ),
    ("Ganar masa muscular", "Omnívoro"): (
        ("Yogur, avena, plátano y nueces", "Cuscús con garbanzos y pollo", "Tortilla con pan integral y tomate"),
        ("Tostadas con queso fresco y fruta", "Pasta con atún y tomate", "Arroz con alubias y verduras"),
    ),
    ("Mejorar hábitos y perder peso", "Omnívoro"): (
        ("Tostada integral con tomate y huevo", "Pollo con patata y judías verdes", "Sopa de verduras con garbanzos"),
        ("Avena con pera y yogur natural", "Ensalada de arroz, atún y pimiento", "Tortilla con calabacín y pan integral"),
    ),
    ("Equilibrado", "Vegetal"): (
        ("Tostada con crema de cacahuete y pera", "Cuscús con calabacín y garbanzos", "Sopa de lentejas y pan integral"),
        ("Yogur de soja con manzana y avena", "Arroz con alubias y pimientos", "Tofu con boniato y ensalada"),
    ),
    ("Ganar masa muscular", "Vegetal"): (
        ("Yogur de soja, avena y frutos secos", "Pasta con soja texturizada y tomate", "Cuscús con garbanzos y verduras"),
        ("Pan integral con hummus y fruta", "Arroz con alubias y aguacate", "Tofu con boniato, brócoli y sésamo"),
    ),
    ("Mejorar hábitos y perder peso", "Vegetal"): (
        ("Tostadas con hummus y tomate", "Ensalada de garbanzos, pepino y arroz", "Tofu con patata y judías verdes"),
        ("Avena con pera y bebida de soja", "Lentejas con verduras y patata", "Sopa de alubias con pan integral"),
    ),
}



def generar_menu(objetivo, estilo, comidas):
    """Combina un menú ilustrativo según objetivo, preferencia y número de comidas."""
    base = (MENUS_VEGETALES if estilo == "Vegetal" else MENUS)[objetivo]
    complemento = (
        "Fruta y yogur de soja natural" if estilo == "Vegetal" else "Fruta y yogur natural"
    )
    resultado = []
    for indice, platos in enumerate((base, *VARIANTES[objetivo, estilo]), 1):
        fila = {"dia": f"Día {indice}"}
        fila.update(zip(("desayuno", "comida", "cena"), platos))
        if comidas == 4:
            fila["merienda"] = complemento
        resultado.append(fila)
    return resultado


RUTINAS = {
    "Ganar masa / fuerza": (
        ("Sentadilla", "Press de pecho", "Remo", "Peso muerto rumano"),
        ("Zancadas", "Press de hombros", "Jalón al pecho", "Puente de glúteo"),
        ("Prensa", "Flexiones", "Remo sentado", "Plancha"),
    ),
    "Bajar de peso / actividad general": (
        ("Caminata o bici suave", "Sentadilla a banco", "Remo", "Flexiones en pared"),
        ("Bici suave", "Puente de glúteo", "Press de pecho", "Plancha"),
        ("Caminata suave", "Zancada asistida", "Remo", "Elevación de talones"),
    ),
    "Tren superior": (
        ("Press de pecho", "Remo", "Press de hombros", "Curl de bíceps"),
        ("Jalón al pecho", "Flexiones", "Elevación lateral", "Extensión de tríceps"),
        ("Remo sentado", "Press inclinado", "Aperturas invertidas", "Plancha"),
    ),
    "Glúteos": (
        ("Hip thrust", "Sentadilla", "Abducción de cadera", "Peso muerto rumano"),
        ("Puente de glúteo", "Zancada asistida", "Subida a un escalón", "Abducción de cadera"),
        ("Prensa", "Peso muerto rumano", "Patada de glúteo", "Plancha lateral"),
    ),
}

SIN_MAQUINAS = {
    "Prensa": "Sentadilla a banco", "Press de pecho": "Flexiones en pared",
    "Remo": "Remo con mochila ligera", "Remo sentado": "Remo con mochila ligera",
    "Jalón al pecho": "Remo con mochila ligera", "Press inclinado": "Flexiones inclinadas en pared",
    "Press de hombros": "Press con botellas ligeras", "Peso muerto rumano": "Bisagra de cadera sin carga",
    "Elevación lateral": "Elevación lateral sin carga", "Aperturas invertidas": "Aperturas invertidas sin carga",
    "Curl de bíceps": "Curl con botellas ligeras", "Extensión de tríceps": "Extensión con botella ligera",
    "Hip thrust": "Puente de glúteo",
}


def generar_rutina(objetivo, nivel, dias, minutos, lugar):
    bloques = RUTINAS[objetivo]
    seleccion = 3 if minutos <= 30 else 4
    series = "2" if nivel == "Principiante" else "3"
    filas = []
    for indice in range(dias):
        ejercicios = bloques[indice % len(bloques)]
        if dias == 4 and objetivo in {"Glúteos", "Tren superior"} and indice == 3:
            ejercicios = RUTINAS["Ganar masa / fuerza"][2]
        for ejercicio in ejercicios[:seleccion]:
            nombre = SIN_MAQUINAS.get(ejercicio, ejercicio) if lugar == "Casa" else ejercicio
            if nombre.startswith("Plancha"):
                dosis = f"{series} × 15–25 segundos"
            elif "suave" in nombre:
                dosis = "8–12 minutos"
            else:
                dosis = f"{series} × 8–12 repeticiones"
            filas.append({"dia": f"Día {indice + 1}", "ejercicio": nombre, "propuesta": dosis})
    return filas