# Cuidarte+ — Informe de seguridad y calidad (ISY1102, Duoc UC)

Contexto permanente para Claude Code. Responder siempre en español latino neutral (sin modismos locales).
Cuando expliques conceptos de IA agéntica, distingue siempre "agente humano" de "agente IA".

## Qué es este proyecto
- Informe de plan y ejecución de pruebas (formato EP3) sobre **Cuidarte+**, sistema chileno de exámenes clínicos. El ERS es el "documento B".
- Equipo: Javier Arancibia, Danilo Quiroz, Luciano Riveros y Felipe Villarroel. Felipe es responsable del capítulo 2.
- Estado: el informe (capítulos 1 a 4) está casi cerrado y falta **ejecutar** los 27 casos y completar el capítulo 5.
- Las fuentes están en `docs/`: ERS (`REQUISITOS_CUIDARTE.pdf`), `AUDITORIA.md`, `Cuidarte-Plus-Stack.docx`, `dump-cuidarteplus.sql` y la última exportación del informe.

## Principio rector (no olvidar)
**Los resultados esperados se derivan del ERS y de la normativa, no del comportamiento actual del código.**
- El software está deliberadamente vulnerable. Que un caso falle contra el código **no es un error del informe**: es un hallazgo que se documenta.
- Nunca "arregles" el sistema ni el ambiente para que un caso apruebe.
- Distingue siempre entre: (a) error del informe, (b) falla esperada por diseño, (c) cosa no verificada.
- Los umbrales que el ERS no define están en la **Tabla 11 (Supuestos y umbrales del equipo)** y se marcan como "decisión del equipo".

## Ambiente (local, docker-compose)
- `{WEB}` = http://localhost:3333 · `{API}` = http://localhost:4444 (Swagger en `{API}/docs`) · PostgreSQL en el puerto 15442 (postgres/postgres).
- Contenedor de la base: `cuidarteplus-postgres-ev`. Base: `cuidarteplus`.
- Stack: Express 4.19 sobre Node 18 (sin middleware central de auth; JWT HS256 de 2 h), React 19 + Vite 7 servido por nginx, PostgreSQL 15. No hay pruebas automatizadas ni CI.
- Si existe `node_modules` en `FRONTEND`, el build de Docker falla (no hay `.dockerignore`).
- `FRONTEND/.env` apunta al puerto 4000; la API real está en el 4444.

## Preparación del ambiente (DM-05 del informe)
1. `docker-compose up -d`; verificar `GET {API}/` → `{name: cuidarteplus, status: ok}`.
2. Semilla: 3 usuarios, 20 pacientes, 86 tipos de examen, 0 exámenes y 0 documentos.
3. Cambiar contraseñas de `admin` (id 1) y `paciente` (id 3); `PUT /usuarios/:id` con `contrasena_hash` (**campo no confirmado en PUT**).
4. Crear las cuentas de DM-01 (`qa_medico1`, `qa_medico2`, auxiliares `qa_*`), los roles `qa_rol_borrar1/2` y el paciente `Nuevo 5` (RUT 9.876.543-3).
5. Registrar `qa_paciente_b` con el RUT 16.234.578-8 (ficha id 11). **Verificar si la API normaliza RUT con puntos**: el dump guarda `16234578-8`.
6. Crear archivos de DM-04 y calcular su SHA-256.
7. Crear exámenes y documentos de DM-03 con `T_MED1` (cada `POST /examenes` y `POST /documentos` tarda ~5 s).
8. Estado base esperado: usuarios 14, pacientes 21, exámenes 8, documentos 7, roles 5. Guardar `pg_dump -Fc`.
- **Restaurar el estado base** (`pg_restore --clean --if-exists`) antes de la fase 2, antes de la fase 3 y después de CP-16.
- **Nunca** usar los usuarios 1 a 3 ni los roles 1 a 3 de la semilla como objetivo de un borrado (varios endpoints de borrado son públicos).

## Convenciones del informe
- `ADM, MED1, MED2, PAC_A, PAC_B` son cuentas (Tabla 7); `T_ADM, T_MED1, T_MED2, T_PAC_A, T_PAC_B` son sus tokens JWT; `T_ESC_PAC` y `T_ESC_MED` pertenecen a `qa_esc_pac` y `qa_esc_med`; `T1` es un token que guarda CP-01.
- `{X.id}` es el id que la API asigna al recurso X. Ejemplo: `{EX_A1.id}`.
- Alias de CP-02 y CP-04: PA = PAC_A, PB = PAC_B, PAC1 = paciente A, PAC2 = paciente B, T_A = T_PAC_A, EX_A/DOC_A = EX_A1/DOC_A1, EX_B/DOC_B = EX_B1/DOC_B1.
- Fase 1 (funcional) CP-01 a CP-13 · Fase 2 (seguridad) CP-14 a CP-23 · Fase 3 (no funcional) CP-24 a CP-27. Se ejecutan en ese orden.
- Numeración de tablas: 6 (herramientas), 7–10 (datos maestros), 11 (supuestos y umbrales), 12 (índice de casos).

## Casos (27)
01 login/logout · 02 credenciales inválidas · 03 registro y contraseñas · 04 paciente no ve datos de otro · 05 pacientes · 06 usuarios · 07 exámenes · 08 eliminación lógica · 09 documentos · 10 paciente ve y descarga · 11 auditoría · 12 matriz de permisos · 13 derechos del titular (condicional a REQ-PROP-01) · 14 límite de intentos y tokens · 15 modificación/apropiación de ficha por RUT · 16 escalamiento y acceso sin auth · 17 SQLi · 18 XSS · 19 validación, archivos y contrato de API · 20 integridad de auditoría y logs · 21 TLS, CORS/CSRF, ZAP · 22 hash y cifrado en reposo · 23 respaldo y recuperación · 24 disponibilidad y migración (72 h) · 25 rendimiento · 26 compatibilidad · 27 usabilidad (5 adultos mayores, SUS ≥ 68).

## Fallas esperadas por diseño (según AUDITORIA.md; documentar, no corregir)
- Sin ruta de logout, refresh ni revocación de token (CP-01, 3.1.2).
- Contraseñas en texto plano; el registro exige mínimo 6 caracteres (el ERS pide 12) (CP-03, CP-22).
- Sin límite de intentos ni helmet; CORS abierto; JWT_SECRET en el repositorio (CP-14, CP-21).
- Registro vincula una ficha por RUT sin verificar al titular (CP-15).
- `POST /usuarios` acepta `rol_id` de cualquier JWT; el médico puede cambiar roles; `/roles` y `DELETE /usuarios/:id` son públicos (CP-16).
- Solo acepta pdf/jpeg/png (el ERS pide también DOC y PPT), límite 10 MB (CP-09, CP-19).
- 5 s de retraso en `POST /examenes`, `POST /documentos` y `GET /pacientes` (antes de autenticar) (CP-25).
- Sin HTTPS: nginx y Express sirven por HTTP. La parte de TLS de CP-21 **falla**. Un proxy TLS local (mkcert + Caddy/nginx) es solo evidencia complementaria y se reporta como "no cumple en la entrega; cumple con proxy del equipo".
- Swagger documenta 26 de 32 operaciones (CP-19).

## Herramientas
Docker y docker-compose · psql (`docker exec`) · pg_dump/pg_restore · Playwright (Chromium, msedge, Firefox, WebKit) · Postman/Newman · jwt.io o `jsonwebtoken` · OWASP ZAP · testssl.sh o nmap · Wireshark · npm audit · JMeter o k6 · Lighthouse y axe-core · Uptime Kuma (72 h, chequeo cada 60 s) · SHA-256 (`Get-FileHash`).
- WebKit de Playwright **no es Safari real**: confirmar en un Safari real (CP-26).
- Carga en una sola máquina: limitar CPU y memoria de los contenedores, fijar el generador a otros núcleos, preferir k6 y declarar el ambiente y la ausencia de latencia de red. Idealmente, usar un segundo equipo.

## Sin verificar todavía (confirmar al ejecutar)
Campo `contrasena_hash` en `PUT /usuarios`, normalización del RUT con puntos, texto del botón "Entrar", política `restart unless-stopped` de CP-24, reemplazo de documento en CP-07.

## Cómo trabajar aquí
- Antes de afirmar algo del sistema, verifícalo contra `AUDITORIA.md`, el dump o el código; no lo supongas.
- Al revisar el informe, entrega una lista priorizada y separa errores nuestros, fallas por diseño y puntos no verificados.
- No reproduzcas contenido normativo largo; cita la norma y el artículo.
- No ejecutes comandos destructivos sobre la base sin confirmar que existe el respaldo del estado base.
