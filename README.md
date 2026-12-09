# Bienvenido/a

> **Nota: ejercicio académico, no es una aplicación real**
>
> Este repositorio es un ejercicio de la asignatura ISY1102 - Calidad y seguridad en el desarrollo de software. No es un sistema en producción ni maneja datos reales de personas: pacientes, exámenes, documentos y usuarios son sintéticos.
>
> Por eso, y porque el ejercicio lo permite, el repositorio incluye a propósito material que en un proyecto real **nunca** se publicaría:
>
> - **Archivos `.env` versionados**, en la raíz y dentro de `BACKEND/` y `FRONTEND/` de cada versión del sistema (`CodigoFuenteETB/` incluida). Contienen el `JWT_SECRET`, los puertos y el nombre del proyecto de Docker.
> - **Claves publicadas en el código y en este README**, como el `JWT_SECRET` y la contraseña de PostgreSQL (`postgres`). Una de las pruebas (CP-14) revisa justamente que la clave del `.env` coincida con la publicada.
> - **Contraseñas de las cuentas de prueba** (`admin`, `qa_medico1`, `paciente` y otras `qa_*`) en los scripts de `resultados/`, en los respaldos de la base de datos (`base.dump`, `respaldo_qa.dump`) y en la evidencia.
> - **Tokens de sesión y datos de ejemplo** en la evidencia y en archivos como `ids.json`.
>
> Todo esto es ficticio y existe solo para poder repetir las pruebas en cualquier equipo, sin configurar nada. **No lo reutilices en ningún sistema real.** Si adaptas este código a uno, genera claves y contraseñas nuevas, saca los `.env` del repositorio (agrégalos a `.gitignore`) y guarda los secretos en un gestor de secretos o en variables de entorno del servidor.

Este proyecto fue desarrollado para la asignatura ISY1102 - Calidad y seguridad en el desarrollo de software. En este repositorio se incluye un Frontend y Backend asociados al Caso A de la asignatura llamado "Sistema de Gestión Cuidarte+".

Cuidarte+ permitirá a médicos registrar pacientes y exámenes médicos, a pacientes visualizar su información clínica y a administradores supervisar, auditar y administrar usuarios y datos del sistema, adicionalmente se debe garantizar el cumplimiento de normativa de protección de datos y estándares de seguridad.

Este proyecto está pensando para ser utilizado de las siguientes maneras:
 - Podrás inicializar el backend y frontend por separado y según tu lo requieras
 - Podrás efectuar análisis de código estático para frontend y backend.
 - Podrás efectuar análisis de código dinámico al levantar ambos servicios.
 - Utilizar docker en lugar de levantar manualmente cada servicio ya que se incluye una imagen para el proyecto completo que inicializa y configura cada elemento del software construido.
 

## Estructura

Abre el proyecto mediante terminal o editor de código de preferencia Visual Studio Code. El software tiene la siguiente estructura de carpetas y archivos
 
```
root
	|/BACKEND
	|/FRONTEND
	|.env
	|.gitignore
	|docker-compose.yml
	|package.json
	|README.md
```
En el archivo `.env` se definen las variables de entorno que utilizará docker al momento de crear las imágenes, por lo que puedes modificarlas en el caso de tener otros servicios corriendo en tu equipo que utilicen los mismos puertos.

1. JWT_SECRET: `0d1d8132f0fde5beabb417b434ff10f1cae8635a461686b0f46ac9c2bbfbd0e8` Llave utilizada para cifrar y generar los tokens de sesión
2. PORT_POSTGRES: `15442` Puerto expuesto que utilizará tu equipo para permitir acceder a la conexión a la base de datos
3. PORT_BACKEND: `4444` Puerto expuesto que utilizará tu equipo para acceder a la API
4. PORT_FRONTEND: `3333` Puerto expuesto que utilizará tu equipo para acceder al cliente - frontend

## Inicialización con Docker
Abre la terminal y situate en la raíz del proyecto y ejecuta el comando:

1. Ejecuta `docker-compose up -d` para levantar todos los servicios
2. El frontend estará disponible en `http://localhost:3333` (o el puerto configurado en .env)
3. El backend estará disponible en `http://localhost:4444` (o el puerto configurado en .env)
4. La base de datos estará disponible para conectarse mediante:
	4.1 Host: `localhost`
	4.2 Port: `15442 `(o el configurado en .env)
	4.3 Database: `cuidarteplus`
	4.4 Nombre de usuario: `postgres`
	4.5 Contraseña: `postgres`


## Pruebas de calidad y seguridad (EP3 ISY1102)

Los resultados de la ejecución de los casos de prueba están en [`resultados/`](resultados/README.md). Esta tabla indica qué herramientas se necesitan para repetir cada caso.

**Requisitos generales:** Docker Desktop (Engine 29.6.1 y Compose 5.2.0) con el ambiente levantado (`docker-compose up -d`), Python 3.13 con `requests`, `playwright` y `Pillow`, y Node.js. Los scripts de cada caso están en `resultados/cpXX.py`; las utilidades comunes en `resultados/qa.py`.

| Caso | Prueba | Herramientas necesarias |
|---|---|---|
| CP-01 | Inicio y cierre de sesión | Playwright (Chromium), Python + requests, decodificación de JWT (base64) |
| CP-02 | Credenciales inválidas | Playwright, Python + requests |
| CP-03 | Registro y política de contraseñas | Playwright, Python + requests, psql |
| CP-04 | Un paciente no ve datos de otro | Playwright, Python + requests |
| CP-05 | Gestión de pacientes | Playwright, Python + requests, psql |
| CP-06 | Administración de usuarios | Playwright, Python + requests, psql |
| CP-07 | Registro y edición de exámenes | Playwright, Python + requests, psql, SHA-256 |
| CP-08 | Eliminación de exámenes y documentos | Playwright, Python + requests, psql |
| CP-09 | Documentos: subida y formatos | Playwright, Python + requests, psql, SHA-256, archivos de prueba (`resultados/gen_dm04.py`; Word y PowerPoint solo para crear los `.doc` y `.ppt`) |
| CP-10 | Paciente ve y descarga sus exámenes | Playwright, Python + requests, psql, SHA-256 |
| CP-11 | Auditoría de acciones críticas | Playwright, Python + requests, psql |
| CP-12 | Matriz de permisos por rol | Playwright, Python + requests, psql, pg_restore |
| CP-13 | Derechos del titular | Playwright, Python + requests, psql |
| CP-14 | Intentos fallidos y tokens inválidos | Python + requests, Node.js + jsonwebtoken 9.0.2 |
| CP-15 | Modificación y apropiación de fichas | Python + requests, psql |
| CP-16 | Escalamiento de privilegios y acceso sin autenticación | Python + requests, Node.js + jsonwebtoken, psql, pg_restore |
| CP-17 | Inyección SQL | Python + requests, Playwright, OWASP ZAP 2.17.0 (Docker), psql |
| CP-18 | XSS almacenado | Playwright (versiones N y N-1) y Edge real |
| CP-19 | Validación, archivos y contrato de la API | Newman 6.1.3 (Docker), Python (`resultados/build_cp19.py`), Playwright |
| CP-20 | Integridad de auditoría y logs | Python + requests, `docker logs`, psql |
| CP-21 | TLS, CORS/CSRF y escaneo | testssl.sh 3.2.4 (Docker), Caddy 2.11.7 (proxy TLS), tcpdump (imagen netshoot) en lugar de Wireshark, OWASP ZAP, npm audit, Playwright, psql |
| CP-22 | Hash de contraseñas y cifrado en reposo | Python + requests, psql, pg_dump |
| CP-23 | Respaldo y recuperación | pg_dump y pg_restore, Docker (segunda instancia de PostgreSQL), Python + requests, SHA-256 |
| CP-24 | Disponibilidad y migración (pendiente) | Uptime Kuma, Docker, pg_dump y pg_restore |
| CP-25 | Rendimiento | k6 2.3.0 (Docker), Lighthouse 13.5.0 (Node.js) con Chromium de Playwright, `docker stats`, matplotlib, Docker con límites de recursos (`resultados/cp25/`) |
| CP-26 | Compatibilidad (pendiente) | Playwright (Chromium, Firefox y WebKit), Chrome y Edge reales, Safari real, tablet y móvil |
| CP-27 | Usabilidad y accesibilidad (pendiente) | axe-core, Lighthouse, participantes de 60 años o más, cuestionario SUS |
| CP-17, 18, 20, 21, 22 | Análisis estático (evidencia complementaria) | SonarQube Community Build 26.10.0.133078 (Java 21) y SonarScanner CLI 8.1.0.6389 (Docker) |

Las versiones de cada herramienta están en la sección 5.5 de `resultados/seccion5_hq.docx`.

## Integración continua (CI)

El repositorio tiene una **etapa rápida de CI** con GitHub Actions (`.github/workflows/ci-rapido.yml`). Repite automáticamente los casos de prueba que solo usan la API, contra las dos iteraciones del sistema, y avisa si algún resultado cambia.

| Iteración | Sistema | Scripts de prueba | API |
|---|---|---|---|
| 1 | `BACKEND/` y `FRONTEND/` (CodigoFuenteB) | `resultados/evaluaciones/` | `localhost:4444` |
| 2 | `CodigoFuenteETB/` | `resultados/examen/` | `localhost:4445` |

**Casos que cubre:** CP-14 (intentos fallidos y tokens inválidos), CP-15 (modificación y apropiación de fichas), CP-16 (escalamiento de privilegios y acceso sin autenticación), CP-20 (integridad de auditoría y logs) y CP-22 (contraseñas y datos almacenados). Son los que no necesitan navegador, y tardan unos pocos minutos en total.

### Cuándo corre

- En cada `push` a `main` y en cada pull request.
- A mano, desde la pestaña **Actions**, con "Run workflow".

Cada iteración es un trabajo independiente (`Iteración 1` e `Iteración 2`). Si falla una, la otra igual termina.

El CI no usa secretos de GitHub: las claves y contraseñas que necesita son las ficticias del repositorio (ver la nota del inicio). En un proyecto real irían en *Settings → Secrets and variables → Actions*.

### Qué hace

1. Levanta solo la base de datos y la API con `docker compose` (no construye el frontend).
2. Para cada caso: restaura la base de datos con `base.dump`, ejecuta el script del caso (sin modificarlo) y lee la evidencia que escribe en `evidencia/CP-XX.txt`.
3. Extrae de esa evidencia unos indicadores (códigos HTTP, conteos, verdadero o falso) y los compara con los valores esperados de la iteración.
4. Publica una tabla de resumen en la ejecución y sube la evidencia como artefacto (`ci-rapido-iteracion-1` y `ci-rapido-iteracion-2`, 30 días).

### Cómo se decide si pasa o falla

Los scripts de prueba no tienen aprobado o fallido: escriben evidencia y una persona la interpreta. Además, muchos casos **documentan defectos conocidos** del sistema (por ejemplo, que un token firmado con la clave publicada en el README sea aceptado). Por eso el CI no pregunta "¿el sistema está bien?", sino **"¿cambió algún resultado respecto de lo esperado?"**.

- **OK:** todos los indicadores coinciden con `resultados/ci/esperado/iterN.json`.
- **CAMBIÓ:** algún indicador es distinto. Puede ser una regresión (algo que protegía dejó de hacerlo) o una mejora (se corrigió un defecto). En los dos casos alguien debe revisarlo.
- **ERROR:** el script terminó con error o no escribió evidencia.

Ejemplo real: entre las dos iteraciones, `GET /pacientes/buscar/rut/{rut}` sin token pasó de responder 200 a 401. Por eso CP-16 tiene esperados distintos en cada iteración (1 y 2 de 6 operaciones rechazadas).

### Archivos

```
.github/workflows/ci-rapido.yml     flujo de trabajo de GitHub Actions
resultados/ci/run_ci.py             ejecuta los casos y compara (Python, solo requests)
resultados/ci/indicadores.json      qué se mide de cada caso (expresiones regulares sobre la evidencia)
resultados/ci/esperado/iter1.json   valores esperados de la iteración 1
resultados/ci/esperado/iter2.json   valores esperados de la iteración 2
resultados/ci/salida/               resultado de la última ejecución local (no se sube al repositorio)
```

### Ejecutarlo en tu equipo

Necesitas Docker, Python 3.13 con `requests`, y Node.js 18 con las dependencias del backend (`npm ci` dentro de `BACKEND/` o de `CodigoFuenteETB/BACKEND/`; los casos CP-14 y CP-16 usan `jsonwebtoken`).

```bash
# Iteración 2 (para la 1, usa la carpeta raíz y los servicios cuidarteplus-postgres-ev y cuidarteplus-backend-ev)
cd CodigoFuenteETB
docker compose up -d --build cuidarteplus-postgres-et cuidarteplus-backend-et
cd ..
python resultados/ci/run_ci.py --iteracion 2
python resultados/ci/run_ci.py --iteracion 2 --casos CP-15,CP-16     # solo algunos casos
```

**Los scripts sobrescriben `evidencia/CP-XX.txt` de esos casos.** Si no quieres perder la evidencia de un informe, haz una copia antes o descarta los cambios con git después.

Para comprobar las expresiones regulares sin levantar nada, usa `--desde-evidencia`: lee la evidencia ya guardada en lugar de ejecutar los scripts.

### Cuando un resultado cambia a propósito

Si corregiste un defecto (o cambió una pantalla o una respuesta) y el cambio es esperado, actualiza el valor de referencia y súbelo en el mismo pull request, para que quede a la vista de quien revisa:

```bash
python resultados/ci/run_ci.py --iteracion 2 --actualizar
git diff resultados/ci/esperado/
```

### Agregar un caso

1. Verifica que el script use solo la API (sin Playwright) y que exista en ambas carpetas, o solo en la que corresponda.
2. Agrega el caso en `resultados/ci/indicadores.json` con una expresión regular por cada resultado que quieras vigilar. El primer grupo de la expresión es el valor que se compara. No uses tiempos, ids ni fechas.
3. Genera el esperado: `python resultados/ci/run_ci.py --iteracion N --casos CP-XX --actualizar`, una vez por iteración.

### Qué no cubre todavía

Esta es solo la primera etapa. Quedan fuera, por ahora:

- Los casos con navegador (Playwright): CP-01 a CP-13, CP-17 a CP-19, CP-26, CP-28 a CP-30.
- CP-21 y CP-23, que usan herramientas y contenedores adicionales (testssl.sh, OWASP ZAP, una segunda instancia de PostgreSQL).
- Accesibilidad y Lighthouse (CP-27), y la parte de carga de página de CP-25.
- CP-25 completo (rendimiento con k6) y CP-24 (3 horas con Uptime Kuma). Dependen de recursos fijos de CPU y memoria y de mucho tiempo, así que no son aptos para un ejecutor compartido de GitHub.
