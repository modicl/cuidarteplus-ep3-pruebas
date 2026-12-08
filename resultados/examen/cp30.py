"""CP-30 (nuevo, ERS v2.0 sección 2.2 y NFR-USAB-4): navegación centrada en el paciente.
Los exámenes se ven y se registran entrando por la ficha del paciente; no debe existir un flujo independiente.
Incluye una carga con 6 sesiones de navegador simultáneas (médicos y admin) haciendo el flujo completo.
Se puede ejecutar en paralelo con CP-25 (carga de fondo); crea su propio paciente con RUT único."""
from qa import *
import random, re, statistics, threading
from playwright.sync_api import sync_playwright


def dv(n):
    s, m = 0, 2
    for d in reversed(str(n)):
        s += int(d) * m; m = 2 if m == 7 else m + 1
    r = 11 - s % 11
    return "0" if r == 11 else "K" if r == 10 else str(r)


e = Ev("CP-30"); e.w("CP-30 navegación centrada en el paciente (ERS v2.0 §2.2, NFR-USAB-4)", time.strftime("%Y-%m-%d %H:%M:%S"))
e.w("Ejecución concurrente con CP-25 (k6 en curso): los tiempos incluyen esa carga de fondo.")
TADM, TM1 = login("admin"), login("qa_medico1")
random.seed(time.time()); N = random.randint(40_000_000, 49_000_000)
RUT = f"{N:,}".replace(",", ".") + "-" + dv(N)


def asegurar(motivo):
    r = api("GET", "/pacientes/buscar/rut/" + RUT, token=TADM)
    if r.status_code == 200:
        return r.json()["id"]
    if motivo != "inicial":
        e.w(f"  [aviso] la ficha {RUT} no existe antes de: {motivo} (CP-25 recargó su base); se vuelve a crear")
    r = api("POST", "/pacientes", token=TADM, body={"rut": RUT, "primer_nombre": "Navegacion", "apellido_paterno": "Ficha", "apellido_materno": "Prueba",
                                                     "fecha_nacimiento": "1960-03-20", "sexo": "M", "email": f"nav{N}@example.com"})
    pid = r.json()["id"]
    for k, tipo in enumerate((1, 3, 1)):
        api("POST", "/examenes", token=TM1, body={"tipo_examen_medico_id": tipo, "paciente_id": int(pid), "diagnosis": f"CP-30 examen previo {k + 1}", "tratamiento": "-"})
    e.w(f"  paciente {RUT} creado (id {pid}) con 3 exámenes")
    return pid


def entrar(pg, usuario):
    pg.goto(WEB + "/login"); pg.get_by_label("Nombre de usuario").fill(usuario); pg.get_by_label("Contraseña").fill(PW[usuario])
    pg.get_by_role("button", name="Entrar").click(); pg.wait_for_url("**/home", timeout=30000)


def menu(pg):
    return [x.strip() for x in pg.locator("nav a, [role=navigation] a, .MuiDrawer-root a, .MuiDrawer-root [role=button]").all_inner_texts() if x.strip()]


def flujo_ficha(pg, usuario, diag, capturas=False, log=None):
    """Pacientes -> buscar RUT -> lista de exámenes -> detalle -> volver -> Nuevo Examen -> crear. Devuelve tiempos y clics."""
    log = log or (lambda *a: None); t = {}; clics = 0; t0 = time.perf_counter()
    pg.get_by_role("link", name="Pacientes").first.click() if pg.get_by_role("link", name="Pacientes").count() else pg.goto(WEB + "/pacientes")
    clics += 1
    pg.get_by_label("Buscar por RUT").wait_for(timeout=30000)
    pg.get_by_label("Buscar por RUT").fill(RUT); pg.get_by_role("button", name="Buscar").click(); clics += 1
    pg.get_by_text("Información del Paciente").wait_for(timeout=30000); t["ficha"] = time.perf_counter() - t0
    # médico y admin: la fila solo ofrece "Editar examen" (lápiz); abre el examen dentro de la misma ficha
    ver = pg.get_by_role("button", name="Editar examen")
    ver.first.wait_for(timeout=30000)
    filas = ver.count(); pie = pg.locator(".MuiTablePagination-displayedRows").all_inner_texts()
    log(f"  {usuario}: ficha con {filas} exámenes en la lista (pie de tabla {pie}) en {t['ficha']:.1f} s | botones de la fila: {pg.locator('tbody tr').first.get_by_role('button').evaluate_all('els=>els.map(e=>e.getAttribute(\"aria-label\"))')}")
    if capturas: pg.screenshot(path=os.path.join(EVD, "CP-30_paso1_ficha_examenes.png"), full_page=True)
    ver.first.click(); clics += 1
    pg.get_by_text("Editar examen").first.wait_for(timeout=30000); pg.wait_for_timeout(1500); t["detalle"] = time.perf_counter() - t0
    log(f"  {usuario}: examen abierto dentro de la ficha (URL {pg.url[len(WEB):]}) | diagnóstico «{pg.input_value('[name=diagnosis]')}» ({t['detalle']:.1f} s)")
    if capturas: pg.screenshot(path=os.path.join(EVD, "CP-30_paso1_detalle.png"), full_page=True)
    pg.get_by_role("tab", name="Listar Exámenes").click(); clics += 1; pg.wait_for_timeout(1000)
    log(f"  {usuario}: vuelve a la lista de la ficha: {pg.get_by_role('button', name='Editar examen').count()} filas")
    pg.get_by_role("tab", name="Nuevo Examen").click(); clics += 1
    pg.get_by_label("Tipo de Examen").wait_for(timeout=30000)
    pre = pg.locator("[name=paciente_id]").locator("xpath=..").inner_text().replace("\n", " ")
    pg.get_by_label("Tipo de Examen").fill("Hemog"); pg.get_by_role("option", name="Hemograma completo").first.click(); clics += 1
    pg.fill("[name=diagnosis]", diag); pg.fill("[name=tratamiento]", "Control")
    if capturas: pg.screenshot(path=os.path.join(EVD, "CP-30_paso1_nuevo_examen.png"), full_page=True)
    with pg.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/examenes"), timeout=30000) as rr:
        pg.get_by_role("button", name="Crear Examen").click(); clics += 1
    t["crear"] = time.perf_counter() - t0
    pg.wait_for_timeout(2000)
    log(f"  {usuario}: paciente preseleccionado «{pre}» | POST /examenes HTTP {rr.value.status} | total {t['crear']:.1f} s, {clics} clics")
    if capturas: pg.screenshot(path=os.path.join(EVD, "CP-30_paso1_tras_crear.png"), full_page=True)
    return t, clics, rr.value.status, pre


e.step(0, "precondición: paciente propio con 3 exámenes")
PID = asegurar("inicial")

with sync_playwright() as p:
    b = p.chromium.launch()

    e.step(1, "MED1 recorre el flujo desde la ficha: buscar, ver exámenes, abrir uno, volver y registrar uno nuevo")
    PID = asegurar("paso 1")
    n_api0 = len(api("GET", f"/examenes/paciente/{PID}", token=TM1).json())
    c = b.new_context(viewport={"width": 1400, "height": 1000}); pg = c.new_page()
    entrar(pg, "qa_medico1"); e.w("menú de MED1:", menu(pg))
    try:
        t, clics, st, pre = flujo_ficha(pg, "MED1", "CP-30 creado desde la ficha", capturas=True, log=e.w)
        n_api1 = len(api("GET", f"/examenes/paciente/{PID}", token=TM1).json())
        ver = pg.get_by_role("button", name="Editar examen")
        e.w(f"exámenes del paciente por API: {n_api0} antes, {n_api1} después | filas visibles en la ficha tras crear: {ver.count()}")
    except Exception as ex:
        e.w("ERROR en el flujo de MED1:", str(ex)[:300]); pg.screenshot(path=os.path.join(EVD, "CP-30_paso1_error.png"), full_page=True)
    c.close()

    e.step(2, "¿existe un flujo independiente de exámenes? (sección 2.2: no debe existir)")
    c = b.new_context(viewport={"width": 1400, "height": 1000}); pg = c.new_page(); entrar(pg, "qa_medico1")
    pg.goto(WEB + "/examenes"); pg.wait_for_timeout(3000)
    tabs = pg.get_by_role("tab").all_inner_texts(); e.w("/examenes (menú 'Exámenes Médicos'): pestañas", tabs)
    filas = pg.locator(".MuiTablePagination-displayedRows").all_inner_texts(); e.w("  lista global de exámenes, pie de tabla:", filas)
    pg.screenshot(path=os.path.join(EVD, "CP-30_paso2_examenes_global.png"), full_page=True)
    try:
        pg.get_by_role("tab", name=re.compile("nuevo examen", re.I)).click(); pg.wait_for_timeout(3000)
        campo = pg.locator("[name=paciente_id]").locator("xpath=..")
        e.w("  formulario independiente, campo paciente:", campo.inner_text().replace("\n", " ") or "(vacío)")
        campo.click(); pg.wait_for_timeout(1500)
        opciones = pg.get_by_role("option").all_inner_texts(); e.w(f"  pacientes elegibles en la lista: {len(opciones)}", opciones[:5])
        objetivo = [o for o in opciones if RUT.replace(".", "") in o.replace(".", "")]
        (pg.get_by_role("option", name=objetivo[0]) if objetivo else pg.get_by_role("option").first).click()
        pg.get_by_label("Tipo de Examen").fill("Glic"); pg.get_by_role("option").first.click()
        pg.fill("[name=diagnosis]", "CP-30 creado sin pasar por la ficha")
        pg.screenshot(path=os.path.join(EVD, "CP-30_paso2_nuevo_examen_independiente.png"), full_page=True)
        with pg.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/examenes"), timeout=30000) as rr:
            pg.get_by_role("button", name="Crear Examen").click()
        e.w(f"  examen creado desde /examenes sin pasar por la ficha: HTTP {rr.value.status} {rr.value.text()[:150]}")
    except Exception as ex:
        e.w("  no se pudo crear desde /examenes:", str(ex)[:300])
    c.close()
    r = api("GET", "/examenes", token=TM1)
    if r.status_code == 200:
        e.w(f"API GET /examenes con MED1 (listado global, sin paciente): HTTP 200, {len(r.json())} exámenes de {len(set(x['paciente_id'] for x in r.json()))} pacientes distintos")
    e.w("API GET /examenes/paciente/{id} (ruta por paciente):", api("GET", f"/examenes/paciente/{PID}", token=TM1).status_code)

    e.step(3, "rol paciente: navegación a sus exámenes")
    c = b.new_context(viewport={"width": 1400, "height": 1000}); pg = c.new_page(); entrar(pg, "paciente")
    e.w("menú de PAC_A:", menu(pg))
    resp = []; pg.on("response", lambda r: resp.append((r.status, r.request.method, r.url[len(API):])) if r.url.startswith(API + "/examenes") else None)
    pg.goto(WEB + "/examenes"); pg.wait_for_timeout(2500)
    ver = pg.get_by_role("button", name="Ver detalles del examen")
    e.w("PAC_A /examenes: filas con 'Ver detalles':", ver.count())
    if ver.count():
        ver.first.click(); pg.wait_for_timeout(3000)
        e.w("  tras 'Ver detalles': URL", pg.url[len(WEB):], "| toasts", pg.locator("[data-sonner-toast]").all_inner_texts())
    e.w("  respuestas de la API:", resp[-4:])
    pg.screenshot(path=os.path.join(EVD, "CP-30_paso3_paciente.png"), full_page=True)
    c.close()
    b.close()

e.step(4, "carga: 6 sesiones de navegador simultáneas (MED1, MED2, ADM x2, MED1 x2) hacen el flujo completo 2 veces")
PID = asegurar("paso 4")
resultados = []; lock = threading.Lock()
def sesion(k, usuario):
    with sync_playwright() as p:
        b = p.chromium.launch(); c = b.new_context(viewport={"width": 1280, "height": 900}); pg = c.new_page()
        try:
            entrar(pg, usuario)
            for ronda in range(2):
                try:
                    t, clics, st, pre = flujo_ficha(pg, f"{usuario}#{k}", f"CP-30 carga s{k} r{ronda}")
                    with lock: resultados.append((usuario, k, ronda, st, t["ficha"], t["detalle"], t["crear"], clics, None))
                except Exception as ex:
                    with lock: resultados.append((usuario, k, ronda, 0, None, None, None, None, str(ex)[:160]))
                    pg.screenshot(path=os.path.join(EVD, f"CP-30_paso4_error_s{k}_r{ronda}.png"))
                pg.goto(WEB + "/home")
        finally:
            b.close()
usuarios = ["qa_medico1", "qa_medico2", "admin", "admin", "qa_medico1", "qa_medico1"]
n0 = len(api("GET", f"/examenes/paciente/{PID}", token=TM1).json())
t0 = time.time(); hs = [threading.Thread(target=sesion, args=(k, u)) for k, u in enumerate(usuarios)]
[h.start() for h in hs]; [h.join() for h in hs]
dur = time.time() - t0
n1 = len(api("GET", f"/examenes/paciente/{PID}", token=TM1).json())
ok = [x for x in resultados if x[3] == 201]
for x in sorted(resultados, key=lambda x: (x[1], x[2])):
    e.w(f"  sesión {x[1]} ({x[0]}) ronda {x[2]}: " + (f"HTTP {x[3]} | ficha {x[4]:.1f} s, detalle {x[5]:.1f} s, creado {x[6]:.1f} s, {x[7]} clics" if x[8] is None else "ERROR " + x[8]))
e.w(f"flujos completos: {len(ok)} de {len(resultados)} en {dur:.1f} s de reloj")
if ok:
    tot = [x[6] for x in ok]; e.w(f"tiempo del flujo (buscar -> ver -> abrir -> volver -> crear): mediana {statistics.median(tot):.1f} s, máximo {max(tot):.1f} s")
e.w(f"exámenes del paciente: {n0} antes de la carga, {n1} después (esperado {n0 + len(ok)})")
e.w("fin", time.strftime("%H:%M:%S"))
