import json
from datetime import timedelta

from datos.ejemplos_presentacion import ENTRENADORES_EJEMPLO
from servicios.gimnasio import (
    DIAS_VENCIMIENTO,
    ZONA,
    ReglaGimnasio,
    instante,
    requerido,
)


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
        with self.repo.escritura() as db:
            if db.execute("SELECT 1 FROM planes_personales LIMIT 1").fetchone():
                raise ReglaGimnasio("Ya hay planes publicados en el catálogo.")
            for entrenador in ENTRENADORES_EJEMPLO:
                identificador = db.execute(
                    "INSERT INTO entrenadores(nombre,especialidad) VALUES (?,?)",
                    (entrenador["nombre"], entrenador["especialidad"]),
                ).lastrowid
                db.execute(
                    "INSERT INTO perfiles_profesores VALUES (?,?,?,?)",
                    (
                        identificador,
                        entrenador["contacto"],
                        entrenador["clases"],
                        entrenador["horario"],
                    ),
                )
                for nombre, horario, descripcion in entrenador["planes"]:
                    db.execute(
                        """INSERT INTO planes_personales(
                               entrenador_id,nombre,horario,descripcion
                           ) VALUES (?,?,?,?)""",
                        (identificador, nombre, horario, descripcion),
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


class CatalogoNutricion:
    def __init__(self, repositorio):
        self.repo = repositorio

    def guardar_menu(self, socio_id, objetivo, preferencia, comidas, menu):
        objetivo = requerido(objetivo, "Objetivo")
        preferencia = requerido(preferencia, "Preferencia")
        if comidas not in (3, 4):
            raise ReglaGimnasio("Selecciona tres o cuatro comidas al día.")
        if len(menu) != 7:
            raise ReglaGimnasio("El plan de nutrición debe incluir los siete días.")

        contenido = json.dumps(menu, ensure_ascii=False)
        with self.repo.escritura() as db:
            if not db.execute(
                "SELECT 1 FROM socios WHERE id=?", (socio_id,)
            ).fetchone():
                raise ReglaGimnasio("Selecciona un socio registrado.")
            plan_id = db.execute(
                """INSERT INTO dietas_semanales(
                       socio_id,objetivo,preferencia,comidas,contenido,creado
                   ) VALUES (?,?,?,?,?,?)""",
                (socio_id, objetivo, preferencia, comidas, contenido, instante()),
            ).lastrowid
        return plan_id

    def menus_socio(self, socio_id):
        planes = self.repo.consultar(
            """SELECT id,objetivo,preferencia,comidas,contenido,creado
               FROM dietas_semanales
               WHERE socio_id=?
               ORDER BY creado DESC,id DESC""",
            (socio_id,),
        )
        for plan in planes:
            plan["menu"] = json.loads(plan.pop("contenido"))
        return planes


def detalles_inicio(gimnasio):
    momento = gimnasio.ahora()
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=ZONA)
    hoy = momento.date()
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
    entradas = [
        entrada for entrada in gimnasio.entradas(dia, dia)
        if gimnasio._fecha_entrada(entrada["fecha_hora"]) <= momento
    ]
    socios_por_numero = {s["numero"]: s["id"] for s in gimnasio.socios()}
    socios_con_entrada = set()
    entradas_unicas = []
    for entrada in entradas:
        socio_id = socios_por_numero.get(entrada["numero"])
        if socio_id in socios_con_entrada:
            continue
        socios_con_entrada.add(socio_id)
        entrada["socio_id"] = socio_id
        entradas_unicas.append(entrada)
    return activos, entradas_unicas, por_vencer, gimnasio.sesiones(dia, dia)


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

VARIANTES_SEMANALES = {
    ("Equilibrado", "Omnívoro"): (
        ("Avena con yogur y frutos rojos", "Quinoa con verduras asadas, garbanzos y huevo", "Salmón al horno con patata y judías verdes"),
        ("Tostada integral con aguacate y tomate", "Lentejas estofadas con verduras y huevo", "Pollo al horno con boniato y ensalada"),
        ("Yogur natural con granola y plátano", "Pasta integral con tomate, champiñones y pavo", "Merluza con arroz integral y brócoli"),
        ("Tortilla francesa con pan integral y fruta", "Ensalada de alubias, atún y verduras", "Albóndigas de pavo con verduras y patata"),
    ),
    ("Ganar masa muscular", "Omnívoro"): (
        ("Tortilla de huevo con avena y fruta", "Arroz integral con pollo y verduras", "Salmón con patata y ensalada"),
        ("Yogur natural con avena, plátano y nueces", "Bocadillo integral de pavo y tomate", "Lentejas con huevo y verduras"),
        ("Tostadas integrales con queso fresco y fruta", "Pasta con atún, tomate y guisantes", "Pollo al horno con arroz y brócoli"),
        ("Avena con leche, plátano y crema de cacahuete", "Bowl de quinoa, huevo y pollo", "Merluza con boniato y verduras"),
    ),
    ("Mejorar hábitos y perder peso", "Omnívoro"): (
        ("Avena con yogur natural y frutos rojos", "Ensalada de garbanzos, pepino y huevo", "Pollo a la plancha con verduras y patata"),
        ("Tostada integral con tomate y queso fresco", "Lentejas con verduras y ensalada", "Pescado al horno con calabacín"),
        ("Yogur natural con manzana y semillas", "Pavo con arroz integral y verduras", "Crema de verduras con tortilla"),
        ("Huevo revuelto con tomate y pan integral", "Ensalada de alubias, atún y verduras", "Merluza con calabaza asada"),
    ),
    ("Equilibrado", "Vegetal"): (
        ("Avena con bebida de soja y frutos rojos", "Quinoa con verduras y garbanzos", "Tofu al horno con patata y judías verdes"),
        ("Tostada integral con hummus y tomate", "Lentejas estofadas con verduras", "Arroz integral con tofu y brócoli"),
        ("Yogur de soja con granola y plátano", "Pasta integral con tomate y alubias", "Boniato asado con tempeh y ensalada"),
        ("Porridge con bebida de avena y fruta", "Ensalada de garbanzos, quinoa y verduras", "Tofu con arroz integral y verduras salteadas"),
    ),
    ("Ganar masa muscular", "Vegetal"): (
        ("Avena con bebida de soja, plátano y nueces", "Arroz integral con tofu y edamame", "Pasta con soja texturizada y tomate"),
        ("Tostadas con hummus y fruta", "Quinoa con garbanzos y verduras", "Tofu con boniato y brócoli"),
        ("Yogur de soja con avena y semillas", "Bowl de arroz, tempeh y verduras", "Lentejas con patata y seitán"),
        ("Tortitas de avena con bebida de soja y fruta", "Pasta integral con tofu y guisantes", "Alubias con arroz y verduras"),
    ),
    ("Mejorar hábitos y perder peso", "Vegetal"): (
        ("Avena con bebida de soja, manzana y canela", "Ensalada de lentejas, pepino y verduras", "Tofu al horno con calabacín y patata"),
        ("Tostada integral con hummus y tomate", "Garbanzos con verduras y arroz integral", "Sopa de alubias y verduras"),
        ("Yogur de soja con pera y avena", "Ensalada de quinoa, tofu y verduras", "Crema de verduras con tempeh"),
        ("Porridge con fruta y semillas", "Lentejas con verduras y boniato", "Salteado de tofu con brócoli y arroz"),
    ),
}

MERIENDAS = {
    "Omnívoro": (
        "Fruta y yogur natural",
        "Pan integral con queso fresco",
        "Plátano y un puñado de frutos secos",
        "Yogur natural con fruta",
        "Hummus con zanahoria",
        "Requesón con fruta",
        "Tostada integral con tomate",
    ),
    "Vegetal": (
        "Fruta y yogur de soja natural",
        "Pan integral con hummus",
        "Plátano y un puñado de frutos secos",
        "Yogur de soja con fruta",
        "Hummus con zanahoria",
        "Edamame",
        "Tostada integral con aguacate",
    ),
}

DIAS_SEMANA = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
NIVELES_RUTINA = ("Principiante", "Intermedio", "Avanzado")
DIAS_ENTRENAMIENTO = (1, 2, 3, 4, 5, 6)
MINUTOS_SESION = (15, 20, 25, 30, 40, 45, 60, 75, 90)
LUGARES_ENTRENAMIENTO = ("Gimnasio", "Casa", "Aire libre")
DISTRIBUCION_ENTRENAMIENTOS = {
    1: (2,),
    2: (0, 3),
    3: (0, 2, 4),
    4: (0, 1, 3, 5),
    5: (0, 1, 3, 4, 6),
    6: (0, 1, 2, 4, 5, 6),
}


def generar_menu(objetivo, estilo, comidas):
    """Combina un menú ilustrativo según objetivo, preferencia y número de comidas."""
    base = (MENUS_VEGETALES if estilo == "Vegetal" else MENUS)[objetivo]
    resultado = []
    platos_semana = (
        base,
        *VARIANTES[objetivo, estilo],
        *VARIANTES_SEMANALES[objetivo, estilo],
    )
    for indice, platos in enumerate(platos_semana):
        fila = {"dia": DIAS_SEMANA[indice]}
        fila.update(zip(("desayuno", "comida", "cena"), platos))
        if comidas == 4:
            fila["merienda"] = MERIENDAS[estilo][indice]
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
    "Movilidad y bienestar": (
        (
            "Caminata suave", "Movilidad de cadera", "Rotaciones de tronco",
            "Elevación de talones",
        ),
        (
            "Bici suave", "Movilidad de hombros", "Sentadilla a banco",
            "Respiración diafragmática",
        ),
        ("Caminata o bici suave", "Gato-vaca", "Puente de glúteo", "Plancha"),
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
    series = {"Principiante": 2, "Intermedio": 3, "Avanzado": 4}[nivel]
    if minutos >= 75:
        series += 1
    dias_entrenamiento = DISTRIBUCION_ENTRENAMIENTOS[dias]
    semana = []
    indice_sesion = 0
    for indice_dia, dia in enumerate(DIAS_SEMANA):
        if indice_dia not in dias_entrenamiento:
            semana.append({"dia": dia, "descanso": True, "ejercicios": []})
            continue

        ejercicios = bloques[indice_sesion % len(bloques)]
        if dias == 4 and objetivo in {"Glúteos", "Tren superior"} and indice_sesion == 3:
            ejercicios = RUTINAS["Ganar masa / fuerza"][2]
        propuesta = []
        for ejercicio in ejercicios[:seleccion]:
            nombre = (
                SIN_MAQUINAS.get(ejercicio, ejercicio)
                if lugar in {"Casa", "Aire libre"} else ejercicio
            )
            if nombre.startswith("Plancha"):
                dosis = f"{series} × 15–25 segundos"
            elif "suave" in nombre:
                dosis = "8–12 minutos"
            else:
                dosis = f"{series} × 8–12 repeticiones"
            propuesta.append({"nombre": nombre, "dosis": dosis})
        semana.append({"dia": dia, "descanso": False, "ejercicios": propuesta})
        indice_sesion += 1
    return semana