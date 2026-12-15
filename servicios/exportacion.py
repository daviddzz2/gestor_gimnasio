import csv
import random
from datetime import date, timedelta
from io import StringIO
from pathlib import Path


_COLUMNAS_CSV = {
    "aforo": (
        ("dia", "Fecha"),
        ("entradas", "Personas que entraron"),
    ),
    "asistencias": (
        ("fecha_hora", "Fecha y hora"),
        ("actividad", "Clase"),
        ("numero_socio", "N.º de socio"),
        ("socio", "Socio"),
        ("asistencia", "Asistencia"),
    ),
}


def preparar_historico_aforo(gimnasio, desde, hasta):
    filas = gimnasio.entradas_por_dia(desde, hasta)
    conteo = {fila["dia"]: fila["entradas"] for fila in filas}
    inicio = date.fromisoformat(desde)
    fin = date.fromisoformat(hasta)
    return [
        {
            "dia": dia.isoformat(),
            "entradas": conteo.get(dia.isoformat(), 0),
        }
        for dia in (
            inicio + timedelta(days=offset)
            for offset in range((fin - inicio).days + 1)
        )
    ]


def generar_csv_historico(gimnasio, tipo, desde, hasta):
    if tipo == "aforo":
        filas = preparar_historico_aforo(gimnasio, desde, hasta)
    elif tipo == "asistencias":
        filas = gimnasio.asistencias_clases(desde, hasta)
    else:
        raise ValueError("Selecciona un tipo de histórico válido.")

    columnas = _COLUMNAS_CSV[tipo]
    contenido = StringIO(newline="")
    escritor = csv.writer(contenido)
    escritor.writerow([etiqueta for _, etiqueta in columnas])
    escritor.writerows(
        [fila.get(clave, "") for clave, _ in columnas]
        for fila in filas
    )
    return contenido.getvalue().encode("utf-8-sig")


def guardar_exportaciones_diarias(gimnasio, directorio, fecha_archivo):
    hasta = gimnasio.ahora().date() - timedelta(days=1)
    desde = hasta - timedelta(days=89)
    directorio = Path(directorio)
    directorio.mkdir(parents=True, exist_ok=True)

    archivos = []
    for tipo in _COLUMNAS_CSV:
        contenido = generar_csv_historico(
            gimnasio, tipo, desde.isoformat(), hasta.isoformat()
        )
        destino = directorio / f"historico_{tipo}_{fecha_archivo.isoformat()}.csv"
        temporal = destino.with_suffix(destino.suffix + ".tmp")
        temporal.write_bytes(contenido)
        temporal.replace(destino)
        archivos.append(destino)
    return archivos


def simular_prevision_aforo(
    historico, fecha_referencia, horizonte=7, escenarios=10_000, semilla=None
):
    if not 1 <= horizonte <= 90:
        raise ValueError("El horizonte debe estar entre 1 y 90 días.")
    if not 100 <= escenarios <= 1_000_000:
        raise ValueError("El número de escenarios debe estar entre 100 y 1 000 000.")

    referencia = date.fromisoformat(fecha_referencia)
    conteos_por_dia = [[] for _ in range(7)]
    todos_los_conteos = []
    for fila in historico:
        dia = date.fromisoformat(fila["dia"])
        cantidad = int(fila["entradas"])
        if cantidad < 0:
            raise ValueError("El histórico no puede contener entradas negativas.")
        conteos_por_dia[dia.weekday()].append(cantidad)
        todos_los_conteos.append(cantidad)

    if not todos_los_conteos or not any(todos_los_conteos):
        raise ValueError("No hay entradas históricas para calcular la previsión.")

    generador = random.Random(semilla)
    previsiones = []
    for desplazamiento in range(1, horizonte + 1):
        dia_futuro = referencia + timedelta(days=desplazamiento)
        opciones = conteos_por_dia[dia_futuro.weekday()] or todos_los_conteos
        simulaciones = sorted(
            generador.choice(opciones) for _ in range(escenarios)
        )
        previsiones.append({
            "dia": dia_futuro.isoformat(),
            "media": round(sum(simulaciones) / escenarios, 1),
            "p10": round(_percentil(simulaciones, 0.10), 1),
            "p90": round(_percentil(simulaciones, 0.90), 1),
        })
    return previsiones


def _percentil(valores, proporcion):
    posicion = (len(valores) - 1) * proporcion
    inferior = int(posicion)
    superior = min(inferior + 1, len(valores) - 1)
    fraccion = posicion - inferior
    return valores[inferior] + (valores[superior] - valores[inferior]) * fraccion
