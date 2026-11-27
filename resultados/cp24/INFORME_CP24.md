# CP-24: Disponibilidad del servicio y actualización con migración de datos segura

**Resultado global: APRUEBA**

## a. Ejecución y ambiente

| Dato | Valor |
|---|---|
| Inicio de la observación | 2026-11-27 00:01:51 |
| Fin de la observación | 2026-11-27 03:01:51 |
| Duración real de la observación | 3 h 00 min 00 s |
| Monitoreo de Uptime Kuma detenido | 2026-11-27 03:01:55 |
| Inicio del guion (incluye preparación) | 2026-11-27 00:00:47 |
| Fin del guion | 2026-11-27 03:02:16 |
| Intervalo de chequeo | 60 s |
| Prevención de suspensión | Windows: SetThreadExecutionState(ES_CONTINUOUS \| ES_SYSTEM_REQUIRED) durante la prueba |
| Sistema operativo | Microsoft Windows 11 Education 10.0.26300 |
| Docker Engine | 29.6.1 (Docker Desktop 4.81.0 (232925)) |
| Docker Compose | 5.2.0 |
| Uptime Kuma | 1.23.17 |
| Imagen de Uptime Kuma | louislam/uptime-kuma@sha256:70233f4acb5163fd2a59a49909cf01e44415cecff13dba69e3a86647a2919f83 |
| PostgreSQL | psql (PostgreSQL) 15.19 |
| Python | 3.13.11 |
| uptime-kuma-api | 1.2.1 |
| Desfase de reloj contenedor menos equipo | 0,036 s (±0,042) a las 2026-11-27 00:01:46; -0,056 s (±0,048) a las 2026-11-27 03:02:16 |

Contenedores de la aplicación con `restart: unless-stopped`: 3 servicios en docker-compose.yml; política efectiva: cuidarteplus-backend-ev = unless-stopped, cuidarteplus-frontend-ev = unless-stopped, cuidarteplus-postgres-ev = unless-stopped.

Eventos de suspensión, reanudación o reinicio del sistema registrados durante la observación: ninguno.

Monitores de Uptime Kuma (intervalo 60 s, sin reintentos): API GET / en http://host.docker.internal:4444/; WEB GET / en http://host.docker.internal:3333/. `host.docker.internal` es la forma de llegar desde el contenedor a los mismos puertos publicados en localhost; el contenedor de Uptime Kuma estaba además en la red cuidarteplus-network. El sondeo usó http://localhost:4444/ y http://localhost:3333/ desde el equipo.

## b. Línea base y comparación

| Tabla o dato | Línea base | Después de actualizar | Después de volver atrás |
|---|---|---|---|
| auditoria | 34 | 34 (huella igual) | 34 (huella igual) |
| documentos_examen | 7 | 7 (huella igual) | 7 (huella igual) |
| examen_medico | 8 | 8 (huella igual) | 8 (huella igual) |
| pacientes | 21 | 21 (huella igual) | 21 (huella igual) |
| roles | 5 | 5 (huella igual) | 5 (huella igual) |
| tipo_examen_medico | 86 | 86 (huella igual) | 86 (huella igual) |
| usuario_roles | 12 | 12 (huella igual) | 12 (huella igual) |
| usuarios | 14 | 14 (huella igual) | 14 (huella igual) |
| Total | 187 | 187 | 187 |
| SHA-256 de DOC_A1 en la base | cdfc0a08e62c80dce3e644171e9fb5eb6a7d4d3ad7c5404aed73ab7e70aeaa99 | cdfc0a08e62c80dce3e644171e9fb5eb6a7d4d3ad7c5404aed73ab7e70aeaa99 | cdfc0a08e62c80dce3e644171e9fb5eb6a7d4d3ad7c5404aed73ab7e70aeaa99 |
| SHA-256 de DOC_A1 descargado por la API | cdfc0a08e62c80dce3e644171e9fb5eb6a7d4d3ad7c5404aed73ab7e70aeaa99 | cdfc0a08e62c80dce3e644171e9fb5eb6a7d4d3ad7c5404aed73ab7e70aeaa99 | cdfc0a08e62c80dce3e644171e9fb5eb6a7d4d3ad7c5404aed73ab7e70aeaa99 |
| Columna examen_medico.eliminado_en | no existe | presente, 0 valores no nulos | no existe |
| Hora del conteo | 2026-11-27 00:01:54 | 2026-11-27 00:18:41 | 2026-11-27 00:47:06 |

La huella es el md5 de todas las filas de cada tabla, calculado sobre las columnas que existían en la línea base, por lo que la columna nueva no cuenta como alteración. En la línea base el login se hizo antes de contar; en los demás puntos se contó antes del login, porque cada login agrega una fila en auditoria.

Comprobación adicional después de las caídas:

| Punto | Cantidades distintas a la línea base | SHA-256 igual |
|---|---|---|
| Después de la caída de la API | auditoria: 34 a 35 | sí |
| Después de la caída de la BD | auditoria: 34 a 36 | sí |

## c. Actualización, volver atrás, login y descarga

| Dato | Valor |
|---|---|
| Inicio de la ventana de actualización | 2026-11-27 00:16:51 |
| Respaldo previo (pg_dump formato custom) | resultados/cp24/respaldo_cp24_previo.dump, 44761 bytes, 2026-11-27 00:16:52, SHA-256 4acc6ae8d3b1224f328c2ce7b2886b8a9a53cc40cca9441040512e5bc768ace8 |
| Orden de detener la aplicación | 2026-11-27 00:16:52 |
| Construcción de las imágenes (docker-compose build --no-cache) | 94,27 s; 3 pasos marcados CACHED (solo imagen base y directorio de trabajo; las instalaciones npm se ejecutaron) |
| Migración aplicada | 2026-11-27 00:18:37 |
| Tiempo sin servicio de la actualización | 106,27 s (API 106,02 s, WEB 106,27 s) |
| Fin de la ventana de actualización | 2026-11-27 00:18:38 |
| Volumen de PostgreSQL conservado | sí (creado 2026-11-27T00:06:40Z antes y después) |
| Imágenes iguales antes y después de construir | no |
| Inicio de volver atrás | 2026-11-27 00:46:51 |
| pg_restore | 0,28 s |
| Duración de volver atrás (hasta API y WEB en 200) | 12,24 s (API 12,24 s, WEB 12,05 s) |
| Fin de volver atrás | 2026-11-27 00:47:04 |

| Punto | Hora | Login HTTP | Descarga HTTP | Bytes | SHA-256 igual al de la línea base |
|---|---|---|---|---|---|
| Verificación previa (antes de la prueba) | 2026-11-27 00:00:47 | 200 | 200 | 2097152 | sí |
| Línea base | 2026-11-27 00:01:52 | 200 | 200 | 2097152 | sí |
| Después de actualizar | 2026-11-27 00:18:41 | 200 | 200 | 2097152 | sí |
| Después de volver atrás | 2026-11-27 00:47:06 | 200 | 200 | 2097152 | sí |
| Después de la caída de la API | 2026-11-27 01:02:19 | 200 | 200 | 2097152 | sí |
| Después de la caída de la BD | 2026-11-27 02:02:19 | 200 | 200 | 2097152 | sí |

## d. Caídas provocadas

Método: `kill -9` al proceso principal del contenedor, ejecutado desde fuera con un contenedor auxiliar que comparte el espacio de procesos del host de Docker (`--pid=host`). Se usó porque simula una muerte inesperada del proceso. No se usó `docker stop` ni `docker kill`: Docker los considera detención manual y restart unless-stopped no actúa.
Demostración previa en un contenedor desechable: con `docker kill`, corriendo 10 s después: no (reinicios: 0); con `kill -9` al proceso, corriendo 10 s después: sí (reinicios: 1).

### Caída de la API (hora 1)

Comando: `docker run --rm --pid=host --entrypoint kill postgres:15-alpine -9 106960`

Hora del comando: 2026-11-27 01:01:55. Contenedor: cuidarteplus-backend-ev. Recuperación automática: sí. Reinicios contados por Docker: cuidarteplus-backend-ev = 1, cuidarteplus-postgres-ev = 0, cuidarteplus-frontend-ev = 0.

| Comprobación (cada 0,25 s) | Falló | Primer fallo | Vuelve a responder | Segundos desde el comando | Errores vistos |
|---|---|---|---|---|---|
| API / | sí | 2026-11-27 01:01:56 | 2026-11-27 01:01:57 | 1,17 | ConnectionError |
| API datos (GET /tipo-examen) | sí | 2026-11-27 01:01:56 | 2026-11-27 01:01:57 | 1,17 | ConnectionError |
| WEB | no | ninguno | no aplica | no aplica | ninguno |
| BD (select 1) | no | ninguno | no aplica | no aplica | ninguno |

Eventos de Docker:

| Hora (reloj de Docker) | Evento | Contenedor | Detalle |
|---|---|---|---|
| 2026-11-27 01:01:56.476 | die | cuidarteplus-backend-ev | exit=137 |
| 2026-11-27 01:01:56.636 | start | cuidarteplus-backend-ev | sin código |

### Caída de la base de datos (hora 2)

Comando: `docker run --rm --pid=host --entrypoint kill postgres:15-alpine -9 88752`

Hora del comando: 2026-11-27 02:01:55. Contenedor: cuidarteplus-postgres-ev. Recuperación automática: sí. Reinicios contados por Docker: cuidarteplus-backend-ev = 1, cuidarteplus-postgres-ev = 1, cuidarteplus-frontend-ev = 0.

| Comprobación (cada 0,25 s) | Falló | Primer fallo | Vuelve a responder | Segundos desde el comando | Errores vistos |
|---|---|---|---|---|---|
| API / | sí | 2026-11-27 02:01:56 | 2026-11-27 02:01:57 | 1,94 | ConnectionError |
| API datos (GET /tipo-examen) | sí | 2026-11-27 02:01:56 | 2026-11-27 02:01:57 | 1,97 | ConnectionError |
| WEB | no | ninguno | no aplica | no aplica | ninguno |
| BD (select 1) | sí | 2026-11-27 02:01:56 | 2026-11-27 02:01:57 | 1,77 | código de salida 2 |

Eventos de Docker:

| Hora (reloj de Docker) | Evento | Contenedor | Detalle |
|---|---|---|---|
| 2026-11-27 02:01:56.642 | die | cuidarteplus-postgres-ev | exit=137 |
| 2026-11-27 02:01:56.784 | die | cuidarteplus-backend-ev | exit=1 |
| 2026-11-27 02:01:56.862 | start | cuidarteplus-postgres-ev | sin código |
| 2026-11-27 02:01:56.984 | start | cuidarteplus-backend-ev | sin código |

Los segundos se miden desde que se envió el comando, con el reloj del equipo, e incluyen el arranque del contenedor auxiliar; por eso son una cota superior.

## e. Disponibilidad por servicio

### API (GET http://localhost:4444/)

| Dato | Uptime Kuma | Sondeo independiente |
|---|---|---|
| Chequeos esperados | 180 | 180 |
| Chequeos registrados | 181 | 180 |
| Chequeos fallidos (todos) | 1 | 1 |
| Chequeos excluidos | 1 | 1 |
| Detalle de exclusiones (chequeos, fallidos) | ventana de actualización: 1, 1 | ventana de actualización: 1, 1 |
| Chequeos considerados | 180 | 179 |
| Fallidos entre los considerados | 0 | 0 |
| Disponibilidad CON exclusiones (evalúa el criterio 4) | 100,000 % | 100,000 % |
| Caída equivalente con exclusiones (fallidos x intervalo) | 0,00 min | 0,00 min |
| Disponibilidad SIN exclusiones, todo incluido (informativa) | 99,448 % | 99,444 % |
| Caída equivalente sin exclusiones | 1,00 min | 1,00 min |
| Proyección a 30 días con exclusiones (min de caída, referencial) | 0,0 | 0,0 |
| Proyección a 30 días sin exclusiones (min de caída, referencial) | 238,7 | 240,0 |

Lista de caídas según los chequeos (inicio = primer chequeo fallido, fin = siguiente chequeo correcto):

| Fuente | Inicio | Fin | Duración (s) | Chequeos fallidos | Origen | Detalle |
|---|---|---|---|---|---|---|
| Uptime Kuma | 2026-11-27 00:17:49 | 2026-11-27 00:18:49 | 59,8 | 1 | ventana de actualización | connect ECONNREFUSED 192.168.65.254:4444 |
| Sondeo | 2026-11-27 00:17:51 | 2026-11-27 00:18:51 | 60,0 | 1 | ventana de actualización | HTTP 0 |

Cortes medidos directamente (muestreo de 0,25 s durante las ventanas y las caídas provocadas):

| Origen | Inicio | Duración (s) |
|---|---|---|
| actualización | 2026-11-27 00:16:52 | 106,02 |
| volver atrás | 2026-11-27 00:46:51 | 12,24 |
| caída provocada de la API | 2026-11-27 01:01:56 | 0,79 |
| caída provocada de la base de datos | 2026-11-27 02:01:56 | 1,59 |

Suma de esos cortes: 120,64 s. Disponibilidad calculada con ellos sobre la observación completa: 98,883 % (informativa; solo cubre lo medido en esos momentos). Proyección referencial: 482,6 min en 30 días.

Porcentaje que muestra el propio Uptime Kuma (incluye todo; clave en horas): 24 h: 99,444 %, 720 h: 99,444 %. Latencia media según Kuma: 5 ms.

### WEB (GET http://localhost:3333/)

| Dato | Uptime Kuma | Sondeo independiente |
|---|---|---|
| Chequeos esperados | 180 | 180 |
| Chequeos registrados | 181 | 180 |
| Chequeos fallidos (todos) | 1 | 1 |
| Chequeos excluidos | 1 | 1 |
| Detalle de exclusiones (chequeos, fallidos) | ventana de actualización: 1, 1 | ventana de actualización: 1, 1 |
| Chequeos considerados | 180 | 179 |
| Fallidos entre los considerados | 0 | 0 |
| Disponibilidad CON exclusiones (evalúa el criterio 4) | 100,000 % | 100,000 % |
| Caída equivalente con exclusiones (fallidos x intervalo) | 0,00 min | 0,00 min |
| Disponibilidad SIN exclusiones, todo incluido (informativa) | 99,448 % | 99,444 % |
| Caída equivalente sin exclusiones | 1,00 min | 1,00 min |
| Proyección a 30 días con exclusiones (min de caída, referencial) | 0,0 | 0,0 |
| Proyección a 30 días sin exclusiones (min de caída, referencial) | 238,7 | 240,0 |

Lista de caídas según los chequeos (inicio = primer chequeo fallido, fin = siguiente chequeo correcto):

| Fuente | Inicio | Fin | Duración (s) | Chequeos fallidos | Origen | Detalle |
|---|---|---|---|---|---|---|
| Uptime Kuma | 2026-11-27 00:17:50 | 2026-11-27 00:18:49 | 59,8 | 1 | ventana de actualización | connect ECONNREFUSED 192.168.65.254:3333 |
| Sondeo | 2026-11-27 00:17:51 | 2026-11-27 00:18:51 | 60,0 | 1 | ventana de actualización | HTTP 0 |

Cortes medidos directamente (muestreo de 0,25 s durante las ventanas y las caídas provocadas):

| Origen | Inicio | Duración (s) |
|---|---|---|
| actualización | 2026-11-27 00:16:52 | 106,27 |
| volver atrás | 2026-11-27 00:46:51 | 12,05 |

Suma de esos cortes: 118,32 s. Disponibilidad calculada con ellos sobre la observación completa: 98,904 % (informativa; solo cubre lo medido en esos momentos). Proyección referencial: 473,3 min en 30 días.

Porcentaje que muestra el propio Uptime Kuma (incluye todo; clave en horas): 24 h: 99,444 %, 720 h: 99,444 %. Latencia media según Kuma: 4 ms.

Objetivo de referencia: 99,5 % mensual equivale a 216 min de caída como máximo en 30 días (43.200 min). En 3 horas equivale a 0,9 min, menos que un solo chequeo fallido con intervalo de 60 s. La proyección a 30 días es solo referencial: 3 horas no permiten medir un mes.

## f. Criterios de aceptación

| Criterio | Evaluación | Dato que lo sustenta |
|---|---|---|
| 1. No se pierde ni altera ninguna fila en la actualización | Cumple | 8 tablas, 187 filas en la línea base; tablas con distinta cantidad: 0; tablas con distinta huella md5: 0; SHA-256 de DOC_A1 igual: sí |
| 2. Tiempo sin servicio de la actualización de 30 min o menos | Cumple | 106,27 s sin servicio (1,77 min) |
| 3. Volver atrás funciona | Cumple | Filas y huellas iguales a la línea base: sí; columna eliminado_en presente: no; esquema igual: sí; imágenes de la versión anterior: sí; login HTTP 200; descarga HTTP 200; SHA-256 igual: sí |
| 4. Disponibilidad de 99,5 % o más (0,9 min de caída como máximo en 3 h), sin actualización, volver atrás ni caídas provocadas | Cumple | Uptime Kuma API: 100,00 % (0 fallidos de 180, 0,00 min); Uptime Kuma WEB: 100,00 % (0 fallidos de 180, 0,00 min); Sondeo API: 100,00 % (0 fallidos de 179, 0,00 min); Sondeo WEB: 100,00 % (0 fallidos de 179, 0,00 min) |
| 5. Recuperación automática en 60 s o menos después de cada caída | Cumple | API: API / 1,17 s, API datos (GET /tipo-examen) 1,17 s (automática) [Cumple]. Base de datos: BD (select 1) 1,77 s, API datos (GET /tipo-examen) 1,97 s (automática) [Cumple] |

**El criterio 4 depende de las exclusiones.** Con todo incluido (informativo): API: 99,448 % según Uptime Kuma y 99,444 % según el sondeo; 120,64 s de cortes medidos cada 0,25 s (2,01 min). WEB: 99,448 % según Uptime Kuma y 99,444 % según el sondeo; 118,32 s de cortes medidos cada 0,25 s (1,97 min). El límite de referencia es 99,5 % y 0,9 min (54 s) en 3 horas.

## g. Resultado global, hallazgos y limitaciones

**CP-24: APRUEBA**

### Hallazgos

- Al caer la base de datos, el proceso de la API terminó por un error no controlado y Docker lo reinició (reinicios: 1). La recuperación dependió de la política de reinicio: sin ella la API habría quedado detenida. Línea de error en su log: `2026-11-27T05:01:56.225840353Z Error: Connection terminated unexpectedly`.
- Ni Uptime Kuma ni el sondeo registraron chequeos fallidos durante la caída de la base de datos, aunque en el muestreo de 0,25 s fallaron GET /tipo-examen y GET /. El corte fue más corto que el intervalo de 60 s; además, GET / responde sin consultar la base, así que una falla de la base que no derribe la API no se vería en estos monitores.
- Volver atrás con pg_restore descarta lo escrito después del respaldo. Filas de auditoría perdidas: 1 (login de verificación posterior a la actualización). En un uso real se perderían también los datos clínicos ingresados en ese intervalo.
- Reconstruir sin cambios de código produce imágenes distintas. El Dockerfile del frontend borra package-lock.json y ejecuta npm install, por lo que cada construcción sin caché puede resolver otras versiones de las dependencias. Para volver atrás fue necesario conservar las imágenes anteriores con otra etiqueta.
- `docker kill` no activa restart unless-stopped: en la demostración el contenedor seguía detenido 10 s después (0 reinicios). Docker lo trata como una detención manual.

### Limitaciones

- La observación duró 3 horas: no permite afirmar la disponibilidad de un mes.
- Con un chequeo cada 60 s, un corte más corto puede quedar entre dos chequeos y no registrarse. Los cortes provocados se midieron aparte cada 0,25 s.
- La aplicación, Uptime Kuma y el sondeo corrieron en el mismo equipo: no se mide la red ni una caída del equipo completo.
- La nueva versión no cambia el código: solo se agrega la columna y se reconstruyen las imágenes sin caché, con el servicio detenido. La construcción requiere acceso a la red y forma parte del tiempo sin servicio; construir antes de detener lo acortaría (no medido).
- Antes de la prueba se hizo un ensayo corto del guion en el mismo equipo (8 minutos, salida fuera de la evidencia). La prueba parte desde el estado base restaurado y con el historial de Uptime Kuma vacío.
- Los criterios aplicados son los de esta ejecución. El informe original pedía 72 horas, 21,6 min de caída como máximo contando las caídas provocadas, y las caídas en las horas 24 y 48; aquí la observación fue de 3 horas, con las caídas en las horas 1 y 2, y el criterio 4 las excluye.
- La ventana de volver atrás también se excluyó del criterio 4, porque es una detención planificada; los datos con todo incluido aparecen en la sección e.
- Chequeos faltantes (huecos mayores que 1,5 intervalos): ninguno.
- Cantidad de chequeos distinta a la esperada: Uptime Kuma API: 181 de 180; Uptime Kuma WEB: 181 de 180.
- Intervalo medio real entre chequeos de Uptime Kuma (API): 59,776 s.
- Los pasos se programaron en minutos exactos desde el inicio, igual que los chequeos del sondeo. Segundos entre un chequeo del sondeo y el comienzo de cada corte: actualización 0,6 s; volver atrás 0,1 s; caída de la API 4,1 s; caída de la base de datos 4,1 s. Por esa coincidencia el sondeo no podía registrar las caídas provocadas ni el volver atrás, que duraron mucho menos que un intervalo. Las duraciones provienen del muestreo de 0,25 s.

## h. Tiempos para la Tabla 50

| Medición real de la ejecución automatizada | Duración | Segundos |
|---|---|---|
| **Tiempo total (de inicio a fin del guion)** | 3 h 01 min 30 s | 10889,5 |
| Observación continua | 3 h 00 min 00 s | 10800,0 |
| Preparación (restaurar, Uptime Kuma, demostración de método) | 0 h 01 min 05 s | 64,7 |
| Actualización (ventana) | 0 h 01 min 47 s | 106,9 |
| Volver atrás (ventana) | 0 h 00 min 12 s | 12,3 |
| Caída de la API (hasta recuperar) | 0 h 00 min 01 s | 1,2 |
| Caída de la base de datos (hasta recuperar) | 0 h 00 min 02 s | 2,0 |
| Exportación, capturas y cierre | 0 h 00 min 25 s | 24,8 |

**ESTIMACIÓN del tiempo manual (no medida).** Supone una persona que ya conoce el sistema y los comandos, sin errores ni repeticiones:

| Actividad manual | Minutos estimados | Dentro de las 3 h de observación |
|---|---|---|
| Preparar Uptime Kuma y los dos monitores | 25 | no |
| Restaurar el estado base y verificar login y descarga | 10 | no |
| Línea base: contar las filas de cada tabla y calcular el SHA-256 | 10 | sí |
| Actualización: aviso, respaldo, detener, construir, migrar, levantar y cronometrar | 20 | sí |
| Comparar filas y SHA-256, probar login y descarga | 10 | sí |
| Volver atrás y verificar | 20 | sí |
| Dos caídas provocadas: ejecutar, cronometrar y verificar | 20 | sí |
| Exportar los datos de Uptime Kuma y tomar capturas | 15 | no |
| Calcular disponibilidad y proyección, y redactar el resultado | 45 | no |

Trabajo activo estimado: 175 min. Duración total estimada: 275 min (180 min de observación más 95 min de actividades antes y después).

Tiempo manual: no medido. La cifra anterior es solo una estimación para la columna de comparación.

## Archivos de evidencia

- Carpeta `resultados/cp24/`: `sondeo.py`, `migracion.sql`, `sondeo.csv`, `kuma_heartbeat.csv`, `kuma_exportacion.json`, `resultados_cp24.json`, `muestras_*.csv`, `logs/`, `respaldo_cp24_previo.dump`, `kuma_panel_eventos.png`, `kuma_monitor_api.png`, `kuma_monitor_web.png`.
- Registro del caso: `resultados/evidencia/CP-24.txt`.
- Reproducción: `resultados/cp24.py` (usa `resultados/cp24_informe.py` para los cálculos y este informe).
- Parte automática: ambiente, estado base, Uptime Kuma, sondeo, línea base, actualización, comparaciones, volver atrás, caídas, exportación, capturas, cálculos e informe.
- Parte manual: abrir Docker, instalar uptime-kuma-api, revisar capturas e informe y registrar el resultado en casos.json.
