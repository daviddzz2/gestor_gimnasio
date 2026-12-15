# Gestor de gimnasio

Aplicación web para gestionar la recepción, los socios, las cuotas y las actividades de un gimnasio. Proyecto de la asignatura **Desarrollo Orientado a Objetos**, desarrollado en Python con NiceGUI y SQLite.

## Funcionalidades

- **Recepción y socios.** Alta, búsqueda, edición y baja de socios, ficha con foto, registro de entradas, historial de cuotas y avisos. El panel de inicio muestra indicadores de recepción y permite exportar el histórico de aforo a CSV.
- **Agenda y asistencia.** Calendario mensual, programación de clases, reservas, lista de espera y control de asistencia. Si se libera una plaza, se asigna al primer socio activo de la lista de espera.
- **Entrenamiento y nutrición.** Gestión de entrenadores, rutinas y planes personales. Los asistentes generan propuestas semanales a partir de reglas y plantillas locales. Los menús generados se pueden guardar en la ficha del socio.
- **Equipamiento y proveedores.** Registro de incidencias, adjuntos de imagen y solicitudes a proveedores.
- **Simulación.** Reloj acelerado con pausa y cambio de velocidad. Las entradas simuladas se ajustan mediante una previsión de aforo calculada en segundo plano. La interfaz incluye un mapa de ocupación.

## Instalación y ejecución

Se necesita **Python 3.12 o posterior**. Abre en VS Code la carpeta que contiene `app.py` y `requirements.txt` y ejecuta los comandos en la **terminal integrada**.

### macOS o Linux

```bash
python3 -m pip install -r requirements.txt
python3 app.py
```

### Windows

```powershell
py -m pip install -r requirements.txt
py app.py
```

Si el navegador no se abre automáticamente, entra en [http://127.0.0.1:8080](http://127.0.0.1:8080). Para detener la aplicación, pulsa `Ctrl+C`.

Los datos se guardan en `datos/gimnasio.db`. Si el archivo no existe, la aplicación lo crea al arrancar.

## Datos de demostración

El ZIP incluye una base de datos SQLite. Para regenerar los datos de presentación, ejecuta desde la raíz del proyecto:

| Sistema | Comando |
|---|---|
| macOS o Linux | `python3 -m persistencia.datos_presentacion` |
| Windows | `py -m persistencia.datos_presentacion` |

**Usa una copia de la base de datos para esta operación.** La carga reemplaza los socios y entrenadores, junto con sus cuotas, fotos, sesiones, reservas, asistencias y otros registros asociados. Las incidencias y las solicitudes a proveedores se conservan.

## Arquitectura

El proyecto utiliza una **arquitectura por capas**. Al reservar una clase, por ejemplo, la interfaz llama al servicio `Gimnasio`. El servicio comprueba el aforo y utiliza `Operaciones` para guardar el resultado en SQLite dentro de una transacción.

| Ruta | Responsabilidad |
|---|---|
| `app.py` | Inicializa los componentes, registra las rutas web y coordina las tareas en segundo plano. |
| `interfaz/` | Contiene las páginas, los formularios, el calendario, el mapa y los eventos de NiceGUI. |
| `servicios/` | Implementa las reglas de negocio, los catálogos y la simulación. |
| `modelos/` | Contiene las clases Python `Socio` y `Cuota`. |
| `persistencia/` | Gestiona la conexión a SQLite, las tablas, las consultas y las transacciones. |
| `tests/` | Contiene las pruebas unitarias. |

### Patrones y decisiones de diseño

- **Repository.** `RepositorioSociosCuotas` encapsula las consultas a SQLite y convierte las filas en objetos `Socio` y `Cuota`. `RepositorioArchivos` centraliza el acceso a las fotos y las solicitudes a proveedores.
- **Inyección de dependencias.** `app.py` crea los repositorios y se los pasa a los servicios. También pasa `RelojSimulacion.ahora` a `Gimnasio`. Esto permite usar repositorios en memoria o un reloj controlado en las pruebas.
- **Transacciones.** `Operaciones.escritura()` agrupa cambios que deben guardarse juntos, como cancelar una reserva y reasignar la plaza. Si falla un paso, se revierte la operación.

## Diagramas

El **diagrama UML de clases** muestra las clases Python, sus atributos, sus métodos y sus relaciones. El **diagrama de entidades y relaciones de SQLite** complementa el UML con las tablas, las claves foráneas y las multiplicidades.

## Pruebas

Ejecuta las pruebas desde la carpeta que contiene `app.py`:

| Sistema | Comando |
|---|---|
| macOS o Linux | `python3 -m unittest discover -s tests -v` |
| Windows | `py -m unittest discover -s tests -v` |
