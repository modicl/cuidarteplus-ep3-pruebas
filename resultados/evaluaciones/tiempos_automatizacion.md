# Tiempos de ejecución automatizada, Cuidarte+

Generado: 2026-11-26 23:17:10 con resultados/medir_tiempos.py.

| Caso | Herramienta | Duración (X min Y,Z s) | Segundos | Resultado del script | Notas |
|---|---|---|---|---|---|
| CP-01 | Python requests + Playwright (Chromium) | 0 min 58,5 s | 58,5 | Ejecución completa. Veredicto registrado en casos.json: falla | Partes: cp01.py = 16,4 s; cp_fix.py (tramo CP-01) = 42,1 s. Se recargó el estado base (base.dump) antes del caso, inicio de la fase 1. Tramo medido dentro de una sola ejecución de cp_fix.py; inicio y fin son los del proceso completo.  Antes de empezar se levantó el ambiente limpio (docker-compose down -v y up -d). Salida de los dos scripts sin diferencias con la evidencia original. |
| CP-02 | Python requests + Playwright (Chromium) | 0 min 4,5 s | 4,5 | Ejecución completa. Veredicto registrado en casos.json: falla | Promedio de 3 ejecuciones; rango 4,5 a 4,5 s. Recargada la base antes de las repeticiones 2 y 3 (mismo estado inicial que la 1). |
| CP-03 | requests + Playwright + psql | 0 min 17,8 s | 17,8 | Ejecución completa. Veredicto registrado en casos.json: falla | - |
| CP-04 | requests + Playwright | 0 min 12,9 s | 12,9 | Ejecución completa. Veredicto registrado en casos.json: aprobado | - |
| CP-05 | requests + Playwright + psql | 0 min 32,2 s | 32,2 | Ejecución completa. Veredicto registrado en casos.json: falla | Se recargó el estado base (base.dump) antes del caso, como en la ejecución original. |
| CP-06 | requests + Playwright + psql | 0 min 19,6 s | 19,6 | Ejecución completa. Veredicto registrado en casos.json: falla | - |
| CP-07 | requests + Playwright + psql | 1 min 30,4 s | 90,4 | Ejecución completa. Veredicto registrado en casos.json: falla | Mismos códigos HTTP que la original; esta vez se capturó el aviso «Documento subido exitosamente» (en la original quedó vacío). |
| CP-08 | requests + Playwright + psql | 0 min 54,2 s | 54,2 | Ejecución completa. Veredicto registrado en casos.json: falla | - |
| CP-09 | requests + Playwright + psql + SHA-256 | 0 min 48,4 s | 48,4 | Ejecución completa. Veredicto registrado en casos.json: falla | - |
| CP-10 | requests + Playwright + psql + SHA-256 | 1 min 26,5 s | 86,5 | Ejecución completa. Veredicto registrado en casos.json: falla | Partes: cp10.py = 22,8 s; cp_fix.py (tramo CP-10) = 63,7 s. Tramo medido dentro de una sola ejecución de cp_fix.py; inicio y fin son los del proceso completo.  |
| CP-11 | requests + Playwright + psql | 0 min 28,1 s | 28,1 | Ejecución completa. Veredicto registrado en casos.json: falla | - |
| CP-12 | requests + Playwright + psql + pg_restore | 4 min 32,6 s | 272,6 | Ejecución completa. Veredicto registrado en casos.json: falla | Partes: cp12.py = 125,3 s; cp12_fix.py = 147,3 s. La evidencia original tiene además complementos agregados fuera de los scripts (repetición de op3 y botones de la lista), que no se midieron. |
| CP-13 | requests + Playwright + psql | 0 min 11,8 s | 11,8 | Ejecución completa. Veredicto registrado en casos.json: falla | Partes: cp13.py = 8,3 s; cp_fix.py (tramo CP-13) = 3,5 s. Tramo medido dentro de una sola ejecución de cp_fix.py; inicio y fin son los del proceso completo.  |
| CP-14 | requests + jsonwebtoken (Node.js) | 1 min 15,2 s | 75,2 | Ejecución completa. Veredicto registrado en casos.json: falla | Se recargó el estado base (base.dump) antes del caso, inicio de la fase 2. |
| CP-15 | requests + psql | 0 min 10,9 s | 10,9 | Ejecución completa. Veredicto registrado en casos.json: falla | - |
| CP-16 | requests + psql + jsonwebtoken | 0 min 26,4 s | 26,4 | Ejecución completa. Veredicto registrado en casos.json: falla | La prueba complementaria y la restauración anotadas al final de CP-16.txt no están en el script y no se midieron. |
| CP-17 | requests + Playwright + psql + OWASP ZAP | 0 min 42,5 s | 42,5 | Ejecución completa. Veredicto registrado en casos.json: aprobado | Partes: cp17.py = 4,2 s; OWASP ZAP = 38,4 s. Se recargó el estado base (base.dump) antes del caso, después de CP-16. ZAP: mismas 2 alertas que la original; el código 2 corresponde a las advertencias por las reglas 40024 y 90018, igual que antes. |
| CP-18 | Playwright (Chromium, Firefox, WebKit, Edge) | 6 min 44,7 s | 404,7 | Ejecución completa. Veredicto registrado en casos.json: aprobado | Partes: cp18.py = 90,3 s; cp18_nav.py N = 178,9 s; cp18_nav.py N-1 = 135,6 s. En las 7 combinaciones no se ejecutó el código inyectado (XSS), como en la original. Edge real fue 158.0.4370.33 (en la original, 156.0.4314.42). |
| CP-19 | Newman + requests + Playwright | 2 min 3,6 s | 123,6 | Ejecución completa. Veredicto registrado en casos.json: falla | Partes: Newman = 103,4 s; cp19.py = 20,2 s. Se recargó el estado base (base.dump) antes del caso, como en la ejecución original. Newman: 59 solicitudes, 118 aserciones, 20 fallidas y los mismos códigos HTTP por solicitud que la original (código 1 = aserciones fallidas, no error). |
| CP-20 | requests + psql + docker logs | 0 min 6,1 s | 6,1 | Ejecución completa. Veredicto registrado en casos.json: falla | Promedio de 3 ejecuciones; rango 6,0 a 6,1 s. Recargada la base antes de las repeticiones 2 y 3 (mismo estado inicial que la 1). |
| CP-21 | requests + Playwright + tcpdump + npm audit + testssl.sh + ZAP | 2 min 23,1 s | 143,1 | Ejecución completa. Veredicto registrado en casos.json: falla | Partes: cp21.py = 28,6 s; testssl.sh 3443 = 39,4 s; testssl.sh 4443 = 39,1 s; OWASP ZAP = 36,2 s. testssl.sh: calificación B en ambos puertos, como la original. ZAP: mismas 10 alertas. |
| CP-22 | requests + psql + pg_dump/pg_restore + grep | 0 min 26,6 s | 26,6 | Ejecución completa. Veredicto registrado en casos.json: falla | El complemento del paso 6 anotado en la evidencia original no está en el script y no se midió. |
| CP-23 | pg_dump/pg_restore + Docker + requests | 0 min 16,8 s | 16,8 | Ejecución completa. Veredicto registrado en casos.json: falla | Partes: cp23.py = 2,2 s; cp23b.py = 14,7 s. cp23.py recarga base.dump por sí mismo al empezar (incluido en su tiempo). Se recargó el estado base después del caso. Interrupción esperada: tras DROP DATABASE la API se cae y el script se corta (igual que en la ejecución original); sigue cp23b.py. |
| CP-24 | Uptime Kuma | - |  | Sin script, no medido | Monitoreo de 72 horas con Uptime Kuma y actualización con migración: no hay script en resultados/ y Uptime Kuma no se levanta con este proyecto. |
| CP-25 | k6 + Lighthouse + Playwright | 52 min 27,4 s | 3147,4 | Ejecución completa. Veredicto registrado en casos.json: falla. Por parte, mismo comportamiento que la original: A, B, D y G sobre el umbral; C, E y F dentro | Partes: A = 9 min 48,2 s (3 rep.); B = 21 min 35,1 s (3 rep.); C = 0 min 36,9 s; D = 4 min 33,8 s; E = 0 min 56,5 s; F = 13 min 10,8 s; G = 1 min 46,1 s. Antes de medir se aplicaron con docker update los límites del informe (API 1 CPU y 512 MiB, PostgreSQL 1 CPU y 1 GiB, frontend 0,5 CPU y 256 MiB). Sin reintentos. run.py recarga base_cp25.dump antes de cada parte A a G: los tiempos incluyen esa recarga, el arranque de k6 y la captura de pantalla (unos 47 s en total sobre los 47 min 7 s que reporta k6 para A, B, C, E, F y G, que suman 47 min 54 s de reloj). Al terminar se recrearon los contenedores para quitar los límites y se cargó base.dump. En F, el p95 global fue 36 ms (original 13 ms) y la CPU máxima de la API 95,2 % (original 86,6 %), sin solicitudes fallidas y con los mismos 10.081 exámenes creados. En D, la primera repetición de /login marcó 8,9 s de carga (las otras cuatro, 4,3 a 4,4 s); medianas: /login carga 4.326 ms y LCP 4.488 ms, /home 4.299 ms y 5.379 ms. |
| CP-26 | Playwright + Safari manual en iPhone | - |  | Sin script, no medido | No hay script de CP-26 (cp18_nav.py pertenece a CP-18). Falta además la parte manual en Safari de iPhone. |
| CP-27 | axe-core + Lighthouse + cuestionario SUS manual | - |  | Sin script, no medido | No hay script de la parte A (axe-core y Lighthouse sobre accesibilidad; axe-core no está instalado). El cuestionario SUS es manual. |

Los scripts no emiten un veredicto: "Ejecución completa" significa que corrieron sin error de ejecución. El veredicto (aprobó o falló) es el ya registrado en casos.json, que no se modificó.

## Total

- Casos medidos: 24 (CP-01, CP-02, CP-03, CP-04, CP-05, CP-06, CP-07, CP-08, CP-09, CP-10, CP-11, CP-12, CP-13, CP-14, CP-15, CP-16, CP-17, CP-18, CP-19, CP-20, CP-21, CP-22, CP-23, CP-25).
- Total: **4760,9 s**, equivalente a **79 min 21 s**.
- Sin CP-25: 1613,5 s (26 min 53 s).
- Fuera del total: ux_check.py (verificación automática de usabilidad, relacionada con CP-27 pero no es su parte A): 0 min 30,3 s, código de salida 0.

## Casos sin medición

- **CP-24**: Monitoreo de 72 horas con Uptime Kuma y actualización con migración: no hay script en resultados/ y Uptime Kuma no se levanta con este proyecto.
- **CP-26**: No hay script de CP-26 (cp18_nav.py pertenece a CP-18). Falta además la parte manual en Safari de iPhone.
- **CP-27**: No hay script de la parte A (axe-core y Lighthouse sobre accesibilidad; axe-core no está instalado). El cuestionario SUS es manual.

## Versiones

| Componente | Versión |
|---|---|
| Sistema operativo | Microsoft Windows 11 Education 10.0.26300 |
| Equipo | AMD Ryzen 7 9800X3D 8-Core Processor, 31 GB de RAM |
| Docker Engine | 29.6.1 (Docker Desktop 4.81.0 (232925)) |
| Docker Compose | 5.2.0 |
| Node.js (equipo) | v25.2.1 |
| Node.js (contenedor de la API) | v18.20.8 |
| Python | 3.13.11 |
| PostgreSQL | psql (PostgreSQL) 15.19 |
| Newman | 6.1.3 |
| k6 | k6 v2.3.0 (commit/e088784614, go1.27.1, linux/amd64) |
| OWASP ZAP | 2.17.0 |
| Lighthouse | 13.5.0 |
| Playwright (casos, Python del sistema) | 1.57.0 |
| Playwright N (CP-18 y CP-25 D) | 1.64.1 |
| Playwright N-1 (CP-18) | 1.63.0 |

## Diferencias entre esta ejecución y el README

- El README.md solo explica cómo levantar el sistema con Docker; no indica comandos ni herramientas por caso. Los comandos se dedujeron de los scripts, sus comentarios de uso, run_cp18_nav.sh, cp25/seq.sh, los logs de resultados/evidencia/ y el informe (informe_texto.txt, anexos_datos.py).
- docker-compose up -d sobre un volumen nuevo solo carga la semilla: faltan las cuentas y datos de prueba. Antes de medir se cargó resultados/base.dump (qa.restore()), fuera de los tiempos.
- La base se recargó en los puntos que describe el informe (antes de las fases 1 y 2, antes de CP-05 y CP-19, después de CP-16 y de CP-23). Se recargó con pg_restore, sin reiniciar contenedores.
- Entorno de los subprocesos: PYTHONIOENCODING=utf-8, PYTHONDONTWRITEBYTECODE=1, PYTHONUNBUFFERED=1 y Git\usr\bin al final del PATH (varios scripts usan grep, wc, tail y head).
- Antes de las partes de CP-01 a CP-22 y de CP-25 D se toma un pg_dump para poder reintentar o repetir desde el mismo estado (fuera de los tiempos). En CP-25 A a G la recarga la hace run.py.
- Partes que no son un cpXX.py: cp_fix.py (CP-01, CP-10, CP-13), cp12_fix.py (CP-12), ZAP (CP-17 y CP-21), cp18_nav.py N y N-1 (CP-18), Newman (CP-19) y testssl.sh sobre un proxy Caddy (CP-21). El proxy, el token de ZAP y build_cp19.py son preparación y no se miden.
- ZAP, Newman y testssl.sh escribieron sus reportes en una carpeta temporal fuera del proyecto, con copias de los planes originales.
- cp19.py solo imprime el resumen guardado en evidencia/newman/resumen_cp19.txt; la ejecución real de Newman se mide como parte aparte.
- SonarQube (evidencia complementaria, no es un caso) no se ejecutó ni se midió. Tampoco cp25/parte_d_android2.py, la ejecución base de 1 usuario (run.py base) ni los pasos ad hoc sin script (prueba complementaria de CP-16 y captura de interfaz de la parte C de CP-25).
- Los scripts que recargan la base por dentro (cp12_fix.py, cp23.py, cp25/run.py y ux_check.py) incluyen esa recarga en su tiempo, porque no se pueden separar sin modificarlos.
- Comparación con la evidencia original (CP-01 a CP-23; CP-25 se comenta en su fila): las diferencias observadas son fechas, identificadores (de auditoría, contenedores y archivos de PostgreSQL), tamaños de respaldo y captura, la fecha de la política de privacidad, el aviso de CP-07, la versión de Edge y textos agregados fuera de los scripts. Los veredictos de casos.json no se volvieron a evaluar.
- Durante la medición el contenedor libreria_pg (ajeno a este proyecto) estaba activo en el mismo equipo.
- CP-25 se lanzó desde PowerShell con un bloqueo temporal de suspensión de Windows (SetThreadExecutionState) activo solo durante la medición. Los límites se aplicaron con docker update usando --memory-swap igual a --memory; el informe no indica ese valor.

## Detalle por parte y repetición

| Caso | Rep. | Parte | Comando | Inicio | Fin | Segundos | Duración | Código de salida | Notas |
|---|---|---|---|---|---|---|---|---|---|
| CP-01 | 1 | cp01.py | python cp01.py | 2026-11-26 21:08:53 | 2026-11-26 21:09:10 | 16,4 | 0 min 16,4 s | 0 | - |
| CP-01 | 1 | cp_fix.py (tramo CP-01) | python cp_fix.py (tramo de CP-01) | 2026-11-26 21:07:02 | 2026-11-26 21:08:52 | 42,1 | 0 min 42,1 s | 0 | Tramo medido dentro de una sola ejecución de cp_fix.py; inicio y fin son los del proceso completo.  |
| CP-02 | 1 | cp02.py | python cp02.py | 2026-11-26 21:09:10 | 2026-11-26 21:09:15 | 4,5 | 0 min 4,5 s | 0 | - |
| CP-02 | 2 | cp02.py | python cp02.py | 2026-11-26 21:09:15 | 2026-11-26 21:09:20 | 4,5 | 0 min 4,5 s | 0 | - |
| CP-02 | 3 | cp02.py | python cp02.py | 2026-11-26 21:09:21 | 2026-11-26 21:09:24 | 4,5 | 0 min 4,5 s | 0 | - |
| CP-03 | 1 | cp03.py | python cp03.py | 2026-11-26 21:09:24 | 2026-11-26 21:09:42 | 17,8 | 0 min 17,8 s | 0 | - |
| CP-04 | 1 | cp04.py | python cp04.py | 2026-11-26 21:09:43 | 2026-11-26 21:09:55 | 12,9 | 0 min 12,9 s | 0 | - |
| CP-05 | 1 | cp05.py | python cp05.py | 2026-11-26 21:09:56 | 2026-11-26 21:10:29 | 32,2 | 0 min 32,2 s | 0 | - |
| CP-06 | 1 | cp06.py | python cp06.py | 2026-11-26 21:10:29 | 2026-11-26 21:10:49 | 19,6 | 0 min 19,6 s | 0 | - |
| CP-07 | 1 | cp07.py | python cp07.py | 2026-11-26 21:10:49 | 2026-11-26 21:12:20 | 90,4 | 1 min 30,4 s | 0 | - |
| CP-08 | 1 | cp08.py | python cp08.py | 2026-11-26 21:12:20 | 2026-11-26 21:13:14 | 54,2 | 0 min 54,2 s | 0 | - |
| CP-09 | 1 | cp09.py | python cp09.py | 2026-11-26 21:13:15 | 2026-11-26 21:14:03 | 48,4 | 0 min 48,4 s | 0 | - |
| CP-10 | 1 | cp10.py | python cp10.py | 2026-11-26 21:14:03 | 2026-11-26 21:14:26 | 22,8 | 0 min 22,8 s | 0 | - |
| CP-10 | 1 | cp_fix.py (tramo CP-10) | python cp_fix.py (tramo de CP-10) | 2026-11-26 21:07:02 | 2026-11-26 21:08:52 | 63,7 | 1 min 3,7 s | 0 | Tramo medido dentro de una sola ejecución de cp_fix.py; inicio y fin son los del proceso completo.  |
| CP-11 | 1 | cp11.py | python cp11.py | 2026-11-26 21:14:27 | 2026-11-26 21:14:55 | 28,1 | 0 min 28,1 s | 0 | - |
| CP-12 | 1 | cp12.py | python cp12.py | 2026-11-26 21:14:55 | 2026-11-26 21:17:01 | 125,3 | 2 min 5,3 s | 0 | - |
| CP-12 | 1 | cp12_fix.py | python cp12_fix.py | 2026-11-26 21:17:01 | 2026-11-26 21:19:28 | 147,3 | 2 min 27,3 s | 0 | - |
| CP-13 | 1 | cp13.py | python cp13.py | 2026-11-26 21:19:29 | 2026-11-26 21:19:38 | 8,3 | 0 min 8,3 s | 0 | - |
| CP-13 | 1 | cp_fix.py (tramo CP-13) | python cp_fix.py (tramo de CP-13) | 2026-11-26 21:07:02 | 2026-11-26 21:08:52 | 3,5 | 0 min 3,5 s | 0 | Tramo medido dentro de una sola ejecución de cp_fix.py; inicio y fin son los del proceso completo.  |
| CP-14 | 1 | cp14.py | python cp14.py | 2026-11-26 21:19:39 | 2026-11-26 21:20:54 | 75,2 | 1 min 15,2 s | 0 | - |
| CP-15 | 1 | cp15.py | python cp15.py | 2026-11-26 21:20:54 | 2026-11-26 21:21:05 | 10,9 | 0 min 10,9 s | 0 | - |
| CP-16 | 1 | cp16.py | python cp16.py | 2026-11-26 21:21:06 | 2026-11-26 21:21:32 | 26,4 | 0 min 26,4 s | 0 | - |
| CP-17 | 1 | cp17.py | python cp17.py | 2026-11-26 21:21:33 | 2026-11-26 21:21:37 | 4,2 | 0 min 4,2 s | 0 | - |
| CP-17 | 1 | OWASP ZAP | docker run --rm -v <tmp>:/zap/wrk:rw ghcr.io/zaproxy/zaproxy:stable zap.sh -cmd -autorun /zap/wrk/plan_run.yaml (plan: plan_cp17.yaml) | 2026-11-26 21:21:37 | 2026-11-26 21:22:16 | 38,4 | 0 min 38,4 s | 2 | - |
| CP-18 | 1 | cp18.py | python cp18.py | 2026-11-26 21:22:16 | 2026-11-26 21:23:47 | 90,3 | 1 min 30,3 s | 0 | - |
| CP-18 | 1 | cp18_nav.py N | <venv pw1641>/python cp18_nav.py N chromium,firefox,webkit,msedge | 2026-11-26 21:23:47 | 2026-11-26 21:26:46 | 178,9 | 2 min 58,9 s | 0 | - |
| CP-18 | 1 | cp18_nav.py N-1 | <venv pw1630>/python cp18_nav.py N-1 chromium,firefox,webkit | 2026-11-26 21:26:46 | 2026-11-26 21:29:01 | 135,6 | 2 min 15,6 s | 0 | - |
| CP-19 | 1 | Newman | docker run --rm -v <tmp>:/etc/newman -v resultados/datos:/datos:ro postman/newman run coleccion_cp19.json -e _env_tmp.json --working-dir /datos --reporters cli,json --reporter-json-export /etc/newman/reporte_cp19.json | 2026-11-26 21:29:03 | 2026-11-26 21:30:46 | 103,4 | 1 min 43,4 s | 1 | - |
| CP-19 | 1 | cp19.py | python cp19.py | 2026-11-26 21:30:46 | 2026-11-26 21:31:06 | 20,2 | 0 min 20,2 s | 0 | - |
| CP-20 | 1 | cp20.py | python cp20.py | 2026-11-26 21:31:07 | 2026-11-26 21:31:13 | 6,1 | 0 min 6,1 s | 0 | - |
| CP-20 | 2 | cp20.py | python cp20.py | 2026-11-26 21:31:14 | 2026-11-26 21:31:20 | 6,0 | 0 min 6,0 s | 0 | - |
| CP-20 | 3 | cp20.py | python cp20.py | 2026-11-26 21:31:21 | 2026-11-26 21:31:27 | 6,1 | 0 min 6,1 s | 0 | - |
| CP-21 | 1 | cp21.py | python cp21.py | 2026-11-26 21:31:36 | 2026-11-26 21:32:05 | 28,6 | 0 min 28,6 s | 0 | - |
| CP-21 | 1 | testssl.sh 3443 | docker run --rm drwetter/testssl.sh --ip 192.168.65.254 localhost:3443 | 2026-11-26 21:32:05 | 2026-11-26 21:32:44 | 39,4 | 0 min 39,4 s | 0 | - |
| CP-21 | 1 | testssl.sh 4443 | docker run --rm drwetter/testssl.sh --ip 192.168.65.254 localhost:4443 | 2026-11-26 21:32:44 | 2026-11-26 21:33:23 | 39,1 | 0 min 39,1 s | 0 | - |
| CP-21 | 1 | OWASP ZAP | docker run --rm -v <tmp>:/zap/wrk:rw ghcr.io/zaproxy/zaproxy:stable zap.sh -cmd -autorun /zap/wrk/plan_run.yaml (plan: plan_cp21.yaml) | 2026-11-26 21:33:24 | 2026-11-26 21:34:00 | 36,2 | 0 min 36,2 s | 0 | - |
| CP-22 | 1 | cp22.py | python cp22.py | 2026-11-26 21:34:01 | 2026-11-26 21:34:27 | 26,6 | 0 min 26,6 s | 0 | - |
| CP-23 | 1 | cp23.py | python cp23.py | 2026-11-26 21:34:28 | 2026-11-26 21:34:30 | 2,2 | 0 min 2,2 s | 1 | Interrupción esperada: tras DROP DATABASE la API se cae y el script se corta (igual que en la ejecución original); sigue cp23b.py. |
| CP-23 | 1 | cp23b.py | python cp23b.py | 2026-11-26 21:34:40 | 2026-11-26 21:34:55 | 14,7 | 0 min 14,7 s | 0 | - |
| CP-25 | 1 | Parte A rep. 1 | python run.py A 1 | 2026-11-26 22:23:32 | 2026-11-26 22:26:49 | 196,5 | 3 min 16,5 s | 0 | k6: 192 s, código 99 (99 = umbral incumplido). |
| CP-25 | 1 | Parte A rep. 2 | python run.py A 2 | 2026-11-26 22:26:49 | 2026-11-26 22:30:04 | 195,8 | 3 min 15,8 s | 0 | k6: 191 s, código 99 (99 = umbral incumplido). |
| CP-25 | 1 | Parte A rep. 3 | python run.py A 3 | 2026-11-26 22:30:04 | 2026-11-26 22:33:20 | 195,9 | 3 min 15,9 s | 0 | k6: 191 s, código 99 (99 = umbral incumplido). |
| CP-25 | 1 | Parte B rep. 1 | python run.py B 1 | 2026-11-26 22:33:20 | 2026-11-26 22:40:33 | 432,3 | 7 min 12,3 s | 0 | k6: 428 s, código 99 (99 = umbral incumplido). |
| CP-25 | 1 | Parte B rep. 2 | python run.py B 2 | 2026-11-26 22:40:33 | 2026-11-26 22:47:44 | 431,4 | 7 min 11,4 s | 0 | k6: 427 s, código 99 (99 = umbral incumplido). |
| CP-25 | 1 | Parte B rep. 3 | python run.py B 3 | 2026-11-26 22:47:44 | 2026-11-26 22:54:55 | 431,4 | 7 min 11,4 s | 0 | k6: 427 s, código 99 (99 = umbral incumplido). |
| CP-25 | 1 | Parte C | python run.py C | 2026-11-26 22:54:55 | 2026-11-26 22:55:32 | 36,9 | 0 min 36,9 s | 0 | k6: 32 s, código 0 (99 = umbral incumplido). |
| CP-25 | 1 | Parte E | python run.py E | 2026-11-26 22:55:32 | 2026-11-26 22:56:29 | 56,5 | 0 min 56,5 s | 0 | k6: 52 s, código 0 (99 = umbral incumplido). |
| CP-25 | 1 | Parte F | python run.py F | 2026-11-26 22:56:29 | 2026-11-26 23:09:40 | 790,8 | 13 min 10,8 s | 0 | k6: 786 s, código 0 (99 = umbral incumplido). |
| CP-25 | 1 | Parte G | python run.py G | 2026-11-26 23:09:40 | 2026-11-26 23:11:26 | 106,1 | 1 min 46,1 s | 0 | k6: 101 s, código 99 (99 = umbral incumplido). |
| CP-25 | 1 | Parte D | <venv pw1641>/python parte_d.py | 2026-11-26 23:11:26 | 2026-11-26 23:16:00 | 273,8 | 4 min 33,8 s | 0 | - |
