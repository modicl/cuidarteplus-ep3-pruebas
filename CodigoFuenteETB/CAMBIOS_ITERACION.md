# Cambios de la iteración (CodigoFuenteETB vs. CodigoFuenteB)

Este documento registra las diferencias entre el código original (`CodigoFuenteB`) y esta
carpeta (`CodigoFuenteETB`). `CodigoFuenteETB` representa una **iteración simulada en la que el
cliente realizó cambios** sobre el sistema. Esos cambios **no son necesariamente** las
correcciones de los hallazgos detectados en las pruebas anteriores: algunos coinciden de forma
parcial con ellos, otros son funcionalidades nuevas y la mayoría de los hallazgos no se tocaron.

Sirve como base para repetir sobre este código las mismas pruebas que ya existen en
`CodigoFuenteB/resultados/evaluaciones`. Además del código, cambió la ERS (v1.1 → v2.0): ver la
sección 7, que cruza los requisitos nuevos con lo que implementa este código.

- Fecha de la comparación: 2026-12-07.
- Método: `diff -r --strip-trailing-cr`, sin `node_modules` (las diferencias solo de CRLF/LF no se cuentan).
- Resultado: 23 archivos modificados, 1 archivo nuevo (`FRONTEND/.dockerignore`) y 1 eliminado (`BACKEND/src/middleware/delay.js`).

> Nota: según las fechas de los archivos, los de `CodigoFuenteB` (21-12-2025, 16:27) son más
> recientes que los de `CodigoFuenteETB` (16:13). Para efectos de las pruebas se trata
> `CodigoFuenteB` como la versión original y `CodigoFuenteETB` como la iteración con cambios del cliente.

---

## 1. Organización de la carpeta `resultados`

La carpeta `CodigoFuenteB/resultados` tiene dos subcarpetas principales (reorganizada el 2026-12-07):

```
resultados/
├── evaluaciones/   ← pruebas antiguas, ejecutadas sobre CodigoFuenteB (CP-01 a CP-27)
└── examen/         ← pruebas nuevas, ejecutadas sobre CodigoFuenteETB (esta iteración)
```

- **`evaluaciones/`**: todo lo que estaba en `resultados/` (scripts `cp01.py` a `cp27.py`, `qa.py`,
  `casos.json`, `evidencia/`, `datos/`, `cp24/`, `cp25/`, dumps, informes y anexos). Queda como línea base.
  Al moverlo se corrigieron solo las rutas que apuntan a la raíz del proyecto, que ahora está dos
  niveles arriba (`ROOT/../..`): `build_cp19.py`, `cp09.py`, `cp14.py`, `cp16.py`, `cp19.py`,
  `cp21.py`, `cp23.py`, `cp24.py` y `medir_tiempos.py` (`PROJ`), y el `cd` de `run_cp18_nav.sh` y
  `cp25/seq.sh`. Las rutas `resultados/...` escritas como texto en informes y anexos no se cambiaron,
  porque describen la ejecución original.
- **`examen/`**: las mismas pruebas, adaptadas y ejecutadas sobre `CodigoFuenteETB`, con su propia
  evidencia, datos e informes. El resultado de cada caso se compara con el de `evaluaciones/` para
  indicar si el cambio del cliente corrigió, mantuvo o empeoró el comportamiento.

---

## 2. Configuración e infraestructura

| Archivo | Cambio |
|-|-|
| `.env` | Puertos: Postgres `15442 → 15443`, backend `4444 → 4445`, frontend `3333 → 3334`. `COMPOSE_PROJECT_NAME`: `cuidarteplus-ev → cuidarteplus-et`. |
| `docker-compose.yml` | Servicios y contenedores renombrados de `-ev` a `-et` (`cuidarteplus-postgres-et`, `cuidarteplus-backend-et`, `cuidarteplus-frontend-et`) y nuevos puertos por defecto. |
| `README.md` | Puertos actualizados (15443, 4445, 3334). |
| `BACKEND/src/openapi.json` | Servidor `http://localhost:4445`; documenta la subida múltiple de solo PDF. |
| `FRONTEND/src/lib/api.jsx` | URL por defecto `http://localhost:4445`; reformateo (comillas dobles y `;`), sin cambio de lógica. |
| `FRONTEND/Dockerfile` | Reemplaza `rm -rf node_modules && npm install` y los parches de rollup/esbuild por `npm ci` con el lockfile; agrega variables `NPM_CONFIG_*` (reintentos y tiempos de espera). |
| `FRONTEND/.dockerignore` (nuevo) | Excluye `node_modules`, `dist`, `.git`, `npm-debug.log` y `README.md`. |
| `package-lock.json` (backend y frontend) | Cambian; los `package.json` son idénticos. |

Ambas versiones usan puertos y contenedores distintos, así que pueden correr al mismo tiempo.

---

## 3. Backend

### 3.1 Se eliminó el retraso artificial de 5 s
Se borró `middleware/delay.js` y se quitó `delayMiddleware(5000)` de:
- `POST /documentos`
- `POST /examenes`, `GET /examenes`, `PUT /examenes/:id`
- `GET /pacientes`

### 3.2 `routes/documentos.js`: subida múltiple y solo PDF
- `upload.single("documento")` → `upload.array("documentos", 10)`: hasta 10 archivos por petición.
- **Campo del formulario renombrado**: `documento` → `documentos`.
- `fileFilter` solo acepta `application/pdf`; antes aceptaba PDF, JPG y PNG.
- Respuesta: `{ documento }` → `{ documentos: [...] }`.
- Auditoría: `DOCUMENTOS_CREAR: subió N documento(s) para examen ID X` (ya no incluye el nombre del archivo).
- Descarga: siempre `Content-Type: application/pdf` (se quitó la detección por extensión).

### 3.3 `routes/examenes.js`: conteo de documentos
Las consultas de listado (`GET /examenes`), detalle (`GET /examenes/:id`) y por paciente
(`GET /examenes/paciente/:id`) agregan `LEFT JOIN documentos_examen` con `GROUP BY` y devuelven
dos campos nuevos: `documentos_count` y `tiene_documentos`.

### 3.4 `routes/pacientes.js`: búsqueda por RUT protegida
`GET /pacientes/buscar/rut/:rut` era público; ahora exige rol `medico` o `admin`.

### 3.5 `routes/users.js`: listado con rol
`GET /usuarios` devuelve además `rol_nombre` y `rol`. Si el usuario autenticado tiene `empresaId`,
obtiene el rol desde `empresa_usuarios`; si no, desde `usuario_roles`.

### 3.6 Base de datos
- `sql/init.sql`: el catálogo `tipo_examen_medico` pasa de 10 a 86 tipos (glicemia, HbA1c,
  perfil tiroideo, TAC, RMN, marcadores tumorales, etc.).
- `sql/dump-cuidarteplus.sql`: solo se agrega un comentario.

---

## 4. Frontend

| Archivo | Cambio |
|-|-|
| `pages/pacientes/PacientesList.jsx` | **Rediseño completo.** Ya no lista todos los pacientes. Ahora se busca al paciente por RUT, se muestran sus datos con un botón "Editar Paciente" y, debajo, sus exámenes con las pestañas "Listar Exámenes" / "Nuevo Examen". Si el RUT no existe, muestra un aviso y "Registrar Nuevo Paciente" con el RUT precargado. |
| `pages/examenes/ExamenForm.jsx` | El tipo de examen se elige con `Autocomplete` (con búsqueda) en lugar de `Select`. Nuevo parámetro `pacienteIdPreseleccionado`. Subida múltiple de PDF con lista de archivos pendientes. |
| `pages/examenes/ExamenDetalle.jsx` | Subida múltiple, solo PDF; textos en plural ("Subir Documentos"). |
| `pages/examenes/ExamenesTabList.jsx` | Nueva columna "Documentos" (ícono + cantidad, o "Sin documentos"). |
| `pages/pacientes/PacientesTabCreate.jsx` | Nuevo parámetro opcional `onCancel`; se quita el encabezado "Editar Cliente". |
| `context/AuthContext.jsx`, `components/Layout.jsx` | El rol se pasa a minúsculas y sin espacios antes de comparar; usa `user.roles[0]` como alternativa. |
| `pages/usuarios/UsuariosTabList.jsx` | Se quita el texto "Usuarios registrados en tu empresa". |
| `pages/informacion/Ayuda.jsx` | Indica que solo se permiten archivos PDF. |
| `validations/pacientes.js` | La validación del RUT pasa a un `.test()`; la regla (regex) es la misma, sigue sin validar dígito verificador. |
| `pages/auth/Register.jsx` | La etiqueta cambia de "RUT (opcional)" a "RUT *", pero el esquema sigue siendo `.optional()`. **La UI indica que es obligatorio y el formulario no lo exige.** |

---

## 5. Impacto en los casos de prueba existentes

Referencia: resultados de `evaluaciones/casos.json`. "Revisar" indica que el cambio del cliente toca
directamente lo que mide el caso; igual se deben re-ejecutar **todos** los casos, porque no se debe
suponer que algo se corrigió sin probarlo.

| Caso | Resultado anterior (resumen) | Qué cambió en esta iteración | Qué revisar |
|-|-|-|-|
| CP-03 Registro | Falla: contraseñas débiles aceptadas | Etiqueta "RUT *" sin validación obligatoria | Que siga aceptando registro sin RUT; inconsistencia UI vs. validación |
| CP-05 Gestión de pacientes | Falla: RUT sin dígito verificador, Estado Civil, HTTP 500 en PUT | Pantalla de pacientes rediseñada (búsqueda por RUT) | **Adaptar el script de UI**: ya no hay pestañas "Listar/Registrar Pacientes" |
| CP-06 Administración de usuarios | Falla: DELETE responde 500 | Listado incluye rol | Columna de rol en la UI; el DELETE no se tocó |
| CP-07 Exámenes | Falla: médico no puede reemplazar documento | Autocomplete de tipo, 86 tipos, alta desde la ficha del paciente | **Adaptar selectores** (Autocomplete en vez de Select) |
| CP-08 Eliminación lógica | Falla parcial | Sin cambios directos | Re-ejecutar |
| CP-09 Formatos de documentos | Falla: .doc/.ppt → HTTP 500; acepta PDF/JPG/PNG | Solo PDF, hasta 10 archivos, campo `documentos` | **Adaptar el campo** a `documentos`; probar JPG/PNG (ahora deberían rechazarse), varios archivos y más de 10 |
| CP-10 Paciente descarga documentos | Falla: descarga no auditada | Descarga siempre como PDF | Re-ejecutar; verificar auditoría de descarga |
| CP-11 Auditoría | Falla parcial | Mensaje de `DOCUMENTOS_CREAR` cambia (sin nombre de archivo) | Comparar trazabilidad |
| CP-12 Matriz de permisos | Falla parcial | `GET /pacientes/buscar/rut` ahora exige médico/admin | Actualizar la celda correspondiente de la matriz |
| CP-15 Apropiación de ficha | Falla: registro vincula ficha por RUT | Sin cambios en el registro | Re-ejecutar |
| CP-16 Escalamiento / acceso sin auth | Falla: varios endpoints públicos | Búsqueda por RUT ya no es pública | Verificar que ese vector ahora responda 401/403 |
| CP-19 Validación de entradas y contrato | Falla: archivos disfrazados, Swagger incompleto | Filtro solo PDF, OpenAPI actualizado | Re-probar archivos disfrazados (el filtro sigue siendo por `mimetype`) y cobertura de Swagger |
| CP-24 Disponibilidad y migración | Aprobado | Contenedores `-et`, `npm ci` en Dockerfile | Ajustar nombres de contenedor; re-ejecutar |
| CP-25 Rendimiento | Falla: retraso artificial de 5 s | Retraso eliminado; consultas con `JOIN`/`GROUP BY` | Medir de nuevo p95; el tiempo debería bajar, revisar el costo del `GROUP BY` |
| CP-26, CP-27 | Sin ejecutar | Pantalla de pacientes nueva | Ejecutar sobre la UI nueva |

Los demás casos (CP-01, CP-02, CP-04, CP-13, CP-14, CP-17, CP-18, CP-20 a CP-23) no tienen cambios
directos en el código, pero se re-ejecutan para confirmar que no hubo regresiones.

---

## 6. Ajustes necesarios en los scripts para correr sobre `CodigoFuenteETB`

Los scripts de `evaluaciones/` tienen valores fijos de la versión original. En la copia para
`examen/` hay que cambiar:

- **Puertos** en `qa.py`: `API = "http://localhost:4445"` y `WEB = "http://localhost:3334"`;
  Postgres en `15443`.
- **Nombre del contenedor** de base de datos: `cuidarteplus-postgres-ev` → `cuidarteplus-postgres-et`
  (lo usan `qa.py` para `psql`, `docker cp` y `pg_restore`).
- Archivos con puertos o contenedores fijos que hay que revisar: `qa.py`, `annex_images.py`,
  `build_cp19.py`, `cp14.py`, `cp17.py`, `cp20.py`, `cp21.py`, `cp22.py`, `cp23.py`, `cp23b.py`,
  `cp24.py`, `cp24_informe.py`, `fase2_datos.py`, `medir_tiempos.py`, `setup_dm05.mjs`.
- **Subida de documentos**: el campo multipart pasa de `documento` a `documentos`, y la respuesta
  de `{ documento }` a `{ documentos: [...] }`. Scripts que envían el campo `documento`:
  `build_cp19.py`, `cp09.py`, `cp11.py`, `cp12.py`, `cp12_fix.py`, `cp20.py`, `cp22.py`.
- **Vectores con imágenes**: `radiografia.jpg` e `imagen.png` (CP-09) y `foto_falsa.jpg` (CP-19, V15)
  antes se aceptaban con HTTP 201; ahora el resultado esperado es el rechazo. Ajustar lo que se
  considera "esperado" en esos casos.
- **Flujos de UI (Playwright)**: la pantalla de pacientes ya no tiene listado ni pestañas (por ejemplo,
  `cp05.py` hace clic en la pestaña "Registrar Paciente", que ya no existe); el tipo de examen es un
  `Autocomplete`. Revisar los selectores de los scripts que recorren `/pacientes` o el formulario de
  exámenes (CP-05, CP-07, CP-18 con `cp18_nav.py`, CP-26 y CP-27).
- **Rutas de salida**: `evidencia/`, `datos/` e informes deben escribirse en `resultados/examen/`
  para no mezclar con la línea base de `evaluaciones/`.
- **Código bajo prueba**: en `evaluaciones/`, `ROOT/../..` apunta a `CodigoFuenteB`. Al copiar los
  scripts a `examen/`, esas mismas rutas (los archivos listados en la sección 1, más `cd` de los `.sh`)
  deben apuntar a `CodigoFuenteB/CodigoFuenteETB`, es decir, `ROOT/../../CodigoFuenteETB`; si no, leerán
  `.env`, `BACKEND/` y `docker-compose.yml` del código original.

### 6.1 Ajustes aplicados en `resultados/examen/` (ejecución del 2026-12-07)

Ya están hechos; esta lista sirve para repetir la ejecución.

- Reemplazo global: puertos 4444→4445, 3333→3334, 15442→15443; contenedores `-ev`→`-et`;
  proyecto y volumen `cuidarteplus-ev`→`cuidarteplus-et` (`cp22.py`, `cp24.py`); rutas
  `resultados/evaluaciones`→`resultados/examen`; código bajo prueba `ROOT/../../CodigoFuenteETB`.
- Campo `documentos` y respuesta `documentos[0]`: `cp09`, `cp11`, `cp12`, `cp12_fix`, `cp20`, `cp22`,
  `build_cp19.py`, `setup_dm05.mjs` y `cp25/k6/e_documentos.js`.
- `cp05.py`: registro por búsqueda de RUT → "Registrar Nuevo Paciente"; paso nuevo 2.2 (RF-2.2).
- `cp07.py`: paso 1b (pestañas de `/examenes`), alta del examen desde la ficha del paciente y
  `Autocomplete` del tipo de examen.
- `cp18.py` y `cp18_nav.py`: ficha por búsqueda de RUT, acordeones de Mis Resultados desplegados y
  detalle del examen con ADM (el paciente recibe 500).
- `cp19.py`: botón "Subir Documentos".
- `cp23.py` y `cp23b.py`: instancias auxiliares en 15444 y 4446 (las de la versión original chocaban
  con los puertos de ETB).
- `cp26.py`: el médico busca el RUT 11.111.111-1 en lugar de leer la tabla, y abre el formulario con el
  botón "Registrar Paciente".
- `cp27.py`: se agrega la pantalla `examen_detalle_medico` (el detalle del paciente responde 500).
- Nuevos: `cp09_multiple.py` (carga múltiple) y `cp10_complemento.py` (respuestas de la API en el
  detalle del paciente y descarga desde Mis Resultados).
- `cp25/run_et.sh`: aplica los límites con `docker update`, corre base, A a G y D, y al final recrea los
  contenedores y carga `base.dump`. `base_cp25.dump` y `perf_data.json` son copias de `evaluaciones/`
  (mismo esquema y mismos datos, para comparar).
- `npm ci` en `CodigoFuenteETB/BACKEND` (CP-14 y CP-16 levantan la API fuera de Docker).
- Informe por caso: `resultados/examen/informe/CP-xx.md`.
- Casos nuevos por la ERS v2.0 (se pueden correr en paralelo con CP-25; crean sus propios datos y
  recrean la ficha si CP-25 recarga su base):
  - `cp28.py`: CP-28, buscar paciente por RUT (RF-2.2), con 20 usuarios simultáneos y prueba de
    enumeración.
  - `cp29.py`: CP-29, carga de múltiples archivos (§2.2, RF-4.3, RF-4.4), con subidas concurrentes. Los
    PDF de prueba se generan en `datos/cp29/` (excluidos de git).
  - `cp30.py`: CP-30, navegación desde la ficha del paciente (§2.2, NFR-USAB-4), con 6 sesiones de
    navegador simultáneas.

---

## 7. Cambios en los requisitos (ERS v1.1 → v2.0)

Fuente: `C:\Users\Villa\Downloads\Cambios-Requisitos-Funcionales-Cuidarte-v1.1-a-v2.0.md`
(resumen de la diferencia entre la ERS v1.1, del 13/04/2026, y la v2.0, del 24/06/2026). Solo cambian
los **requisitos funcionales** y la funcionalidad del producto (sección 2.2). Los no funcionales, las
reglas de negocio y el stack no cambian.

Las pruebas de `examen/` se evalúan contra la **ERS v2.0**; las de `evaluaciones/` se hicieron contra la v1.1.

### 7.1 Qué cambió en la ERS

| Cambio | Detalle |
|-|-|
| Eliminado (2.2) | "Carga y visualización de documentos médicos" como funcionalidad aparte. RF-3.x y RF-4.x siguen vigentes. |
| Agregado (2.2) | Navegación centrada en el paciente: los exámenes se ven y registran **desde el registro del paciente**; no debe haber un flujo independiente de exámenes. |
| Agregado (2.2) | La carga de exámenes debe permitir **múltiples archivos** por examen. |
| Nuevo RF-2.2 | Médico o administrador puede **buscar un paciente** para saber si está registrado (Alta/Esencial). |
| Renumeración RF-2 | Los RF-2.2 a RF-2.7 de la v1.1 pasan a ser RF-2.3 a RF-2.8 (mismo texto). |

### 7.2 Renumeración y casos afectados

La trazabilidad de los casos (en `evaluaciones/informe_texto.txt`) usa los IDs de la v1.1. En `examen/`
hay que usar los de la v2.0:

| ID v1.1 | ID v2.0 | Requisito | Casos que lo citan |
|-|-|-|-|
| RF-2.1 | RF-2.1 | Autorregistro (rol paciente por defecto) | CP-03 |
| — | **RF-2.2** | **Buscar paciente (nuevo)** | ninguno: requiere caso nuevo o ampliar CP-05 |
| RF-2.2 | RF-2.3 | Registrar paciente | CP-05 |
| RF-2.3 | RF-2.4 | Editar paciente | CP-05, CP-13 |
| RF-2.4 | RF-2.5 | Visualizar paciente | CP-05 |
| RF-2.5 | RF-2.6 | Administrador visualiza usuarios | CP-06 |
| RF-2.6 | RF-2.7 | Administrador edita usuario y roles | CP-06, CP-16 |
| RF-2.7 | RF-2.8 | Administrador elimina usuario | CP-06, CP-11 |

Cuidado al reemplazar: hacerlo de mayor a menor (RF-2.7 → RF-2.8 primero), o un reemplazo en
cadena dejará todo en RF-2.8.

### 7.3 Requisitos v2.0 contra el código de `CodigoFuenteETB`

| Requisito v2.0 | ¿Lo implementa ETB? | Qué probar |
|-|-|-|
| RF-2.2 Buscar paciente | **Sí**: `GET /pacientes/buscar/rut/:rut`, ahora solo médico/admin, y buscador por RUT en `/pacientes`. | Paciente existente (200), no existente (404 y oferta de registro), rol paciente (403), sin token (401), RUT mal formado o inyección. La búsqueda **no se registra en la auditoría** (decidir si es acción crítica según RF-5.1). |
| Navegación paciente → exámenes | **Parcial**: la ficha del paciente ya muestra y crea exámenes, pero **sigue existiendo** la ruta `/examenes` y el menú "Exámenes Médicos" para admin y médico. Eso contradice "no debe existir un flujo independiente de exámenes". | Verificar si desde `/examenes` un médico puede crear o ver exámenes sin pasar por el paciente. Para el rol paciente, el menú de exámenes es su acceso natural (RF-4.1). |
| Múltiples archivos por examen | **Sí**: hasta 10 archivos por subida, 10 MB cada uno; la BD ya era 1 examen → N documentos. | Subir 1, varios, 10 y 11 archivos; uno inválido mezclado con válidos (¿se rechaza todo o se guarda parcialmente?); tiempo de subida y descarga ≤ 10 s (RF-4.4). |
| RF-4.3 Formatos (PDF, DOC, PPT, JPG, PNG) | **No**: ETB **solo acepta PDF**. Antes aceptaba PDF/JPG/PNG (CP-09 fallaba por DOC y PPT); ahora se aleja más del requisito. | CP-09 debería fallar con 4 de 5 formatos rechazados, salvo que el equipo confirme la inconsistencia 1 (ver 7.4). |
| RF-3.x, RF-4.1, RF-4.2, RF-4.4, RF-5.1, RF-1.x | Sin cambios en la ERS. | Re-ejecutar los casos actuales (sección 5). |

### 7.4 Inconsistencias de la ERS v2.0 (anotar en el informe)

1. **RF-4.3 contradice la sección 2.2**: RF-4.3 dice "un documento" por examen (PDF, DOC, PPT, JPG, PNG)
   y la 2.2 exige múltiples archivos. Criterio propuesto para las pruebas: **varios archivos** (2.2) y
   **los cinco formatos** de RF-4.3, hasta que el equipo lo confirme. Con ese criterio, el "solo PDF"
   de ETB es una falla.
2. **RF-5.1 menciona "clientes, contratos"**; debería decir pacientes, exámenes, usuarios y documentos.
   Son restos de **Atlas**, que el glosario (1.3) de la propia ERS define como "plataforma web de gestión
   de clientes, contratos desarrollada por CreaLAB". Verificado en `docs/REQUISITOS_CUIDARTE+.pdf`
   (v1.1): ahí ya están RF-5.1 con "clientes, contratos", la entrada "Atlas" del glosario y el
   encabezado de página "[Nombre del proyecto]" sin reemplazar. Es decir, la ERS se armó sobre la
   plantilla de Atlas y los errores vienen desde la v1.1. El código también tiene conceptos de ese
   dominio (`empresaId` y `empresa_usuarios` en `users.js` y `audit.js`; `/public/contratos` y el
   registro vía `POST /empresas` en `api.jsx`); que vengan de la misma base es una deducción, no está
   verificado.
3. **El flujo paciente → exámenes está duplicado**: NFR-USAB-4 (ya en la v1.1) y la sección 2.2. Se
   tratan como el mismo requisito.
4. **La sección 2.3 sigue diciendo** "Cada usuario debe pertenecer a una o más empresas", que no aplica
   al dominio (también resto de Atlas; verificado en la v1.1). Relacionado: `GET /usuarios` en ETB
   tiene una rama por `empresaId`.

Para el informe, estos puntos se reportan como **defectos del documento de requisitos**, no del
código: no se prueba que un usuario pertenezca a empresas ni que se auditen clientes o contratos.

### 7.5 Casos de prueba nuevos o ampliados para `examen/`

- **RF-2.2 Buscar paciente**: caso nuevo (o ampliación de CP-05) con paciente existente, no existente,
  acceso denegado al rol paciente, sin token y entradas inválidas.
- **Navegación centrada en el paciente**: ampliar CP-07 o CP-27 para verificar que los exámenes se
  registran y consultan desde la ficha del paciente, y documentar qué pasa con `/examenes`.
- **Carga múltiple**: ampliar CP-09 (límites de 10 archivos y 10 MB, formatos de RF-4.3, mezcla de
  válidos e inválidos), CP-19 (archivos disfrazados en lote) y CP-25 (tiempo de subida y descarga ≤ 10 s
  con varios archivos).
- **Trazabilidad**: actualizar la matriz con los IDs RF-2.x de la v2.0 (tabla 7.2).
