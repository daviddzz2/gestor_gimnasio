## Datos para una presentación

Para sustituir los socios y entrenadores actuales por un conjunto demostrativo
(incluye cuotas, rutinas, asistencias, clases y reservas), ejecuta desde la raíz:

```powershell
python -m persistencia.datos_presentacion
```

La carga reemplaza los registros de socios y entrenadores y sus datos asociados.
Los demás datos del gimnasio, como proveedores e incidencias, se conservan.
Incluye 32 socios (30 activos) y sus cuotas de demostración. Al iniciar la
aplicación, si ya hay socios activos pero todavía no existen cuotas, se genera
un historial inicial de tres periodos por socio.
La sección Avisos muestra cuotas vencidas, sin registrar o próximas a vencer
dentro de los siguientes 7 días, según la fecha simulada.

Los asistentes de Nutrición y Rutinas generan propuestas para los siete días;
el menú se adapta al objetivo, preferencia alimentaria y número de comidas, y
la rutina distribuye los entrenamientos y descansos según la frecuencia.
Los ajustes de la esquina superior derecha permiten guardar la vista y el tema
preferidos en el navegador.

En Inicio se puede descargar desde el gráfico un CSV con todo el histórico de
aforo. El archivo se genera en un hilo para no bloquear la interfaz. La
previsión Monte Carlo se ejecuta en segundo plano y ajusta las entradas de la
simulación sin mostrarse.
