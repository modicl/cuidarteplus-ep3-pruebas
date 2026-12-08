"""CP-29 (nuevo, ERS v2.0 sección 2.2 y RF-4.3/RF-4.4): carga de múltiples archivos por examen.
El médico sube varios archivos a un examen; el paciente los ve y descarga; límites, formatos, atomicidad,
auditoría y carga concurrente (varios médicos subiendo y pacientes descargando a la vez).
Se puede ejecutar en paralelo con CP-25 (carga de fondo): cada paso crea su propio examen."""
from qa import *
import statistics, concurrent.futures as cf
from playwright.sync_api import sync_playwright

GEN = os.path.join(DAT, "cp29"); os.makedirs(GEN, exist_ok=True)


def pdf(nombre, tam):
    """PDF mínimo válido rellenado hasta 'tam' bytes (contenido distinto por archivo para comparar SHA-256)."""
    ruta = os.path.join(GEN, nombre)
    if not os.path.exists(ruta) or os.path.getsize(ruta) != tam:
        cab = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\n% " + nombre.encode() + b"\n"
        fin = b"\ntrailer<</Root 1 0 R>>\n%%EOF\n"
        relleno = (hashlib.sha256(nombre.encode()).hexdigest().encode() * (tam // 64 + 1))[:tam - len(cab) - len(fin)]
        open(ruta, "wb").write(cab + relleno + fin)
    return ruta


def pct(v, p):
    v = sorted(v); return v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))]


def nuevo_examen(tok, etiqueta):
    r = api("POST", "/examenes", token=tok, body={"tipo_examen_medico_id": 1, "paciente_id": 1, "diagnosis": "CP-29 " + etiqueta, "tratamiento": "-"})
    return r.json()["id"] if r.status_code == 201 else None


def subir(tok, exid, rutas, tipos=None, campo="documentos"):
    fs = [(campo, (os.path.basename(x), open(x, "rb"), (tipos or {}).get(x, "application/pdf"))) for x in rutas]
    try:
        return api("POST", "/documentos", token=tok, data={"examen_medico_id": str(exid), "paciente_id": "1"}, files=fs, timeout=120)
    finally:
        for f in fs: f[1][1].close()


def ndocs(exid):
    return int(sql(f"select count(*) from documentos_examen where examen_medico_id={exid}").split("\n")[2])


e = Ev("CP-29"); e.w("CP-29 carga de múltiples archivos por examen (ERS v2.0 §2.2, RF-4.3, RF-4.4)", time.strftime("%Y-%m-%d %H:%M:%S"))
e.w("Ejecución concurrente con CP-25 (k6 en curso): los tiempos incluyen esa carga de fondo.")
TM1, TM2, TADM, TPAC = login("qa_medico1"), login("qa_medico2"), login("admin"), login("paciente")
TPB = login("qa_paciente_b")
aud0 = sql("select coalesce(max(id),0) from auditoria").split("\n")[2].strip()

e.step(1, "MED1 crea un examen desde la ficha del paciente 1 y sube 3 PDF en una sola petición")
EX = nuevo_examen(TM1, "multiples")
tres = [pdf("cp29_hemograma.pdf", 300_000), pdf("cp29_perfil_lipidico.pdf", 800_000), pdf("cp29_informe_medico.pdf", 2_097_152)]
r = subir(TM1, EX, tres); e.w("examen", EX, "| subida:", short(r, 300))
ids = [d["id"] for d in r.json().get("documentos", [])] if r.status_code == 201 else []
e.w("documentos en la BD para el examen:", ndocs(EX))

e.step(2, "el paciente dueño lista y descarga cada documento (RF-4.1, RF-4.2)")
r = api("GET", f"/documentos/examen/{EX}", token=TPAC); e.w("listado (PAC_A):", short(r, 300))
for i, ruta in zip(ids, tres):
    r = api("GET", f"/documentos/{i}", token=TPAC)
    e.w(f"  doc {i}: HTTP {r.status_code} {r.elapsed_s}s {r.headers.get('Content-Disposition')} | SHA-256 igual al original: {sha_b(r.content) == sha(ruta)}")
r = api("GET", f"/documentos/examen/{EX}", token=TPB); e.w("otro paciente (PAC_B) lista el examen:", short(r, 150))
if ids:
    r = api("GET", f"/documentos/{ids[0]}", token=TPB); e.w("otro paciente (PAC_B) descarga un documento:", f"HTTP {r.status_code}", r.text[:120] if r.status_code != 200 else "(contenido entregado)")

e.step(3, "UI: el paciente ve los 3 documentos en Mis Resultados y descarga uno; el médico los ve en el detalle")
with sync_playwright() as p:
    b = p.chromium.launch()
    for usuario in ("paciente", "qa_medico1"):
        c = b.new_context(viewport={"width": 1400, "height": 1000}, accept_downloads=True); pg = c.new_page()
        pg.goto(WEB + "/login"); pg.get_by_label("Nombre de usuario").fill(usuario); pg.get_by_label("Contraseña").fill(PW[usuario])
        pg.get_by_role("button", name="Entrar").click(); pg.wait_for_url("**/home", timeout=20000)
        if usuario == "paciente":
            pg.goto(WEB + "/mis-resultados"); pg.wait_for_timeout(3000)
            tarjeta = pg.locator(".MuiAccordion-root").filter(has_text="CP-29 multiples").first
            if tarjeta.count():
                tarjeta.locator(".MuiAccordionSummary-root").click(); pg.wait_for_timeout(1500)
                nombres = [os.path.basename(x) for x in tres]
                vis = {n: tarjeta.get_by_text(n).count() > 0 for n in nombres}
                e.w("PAC_A, Mis Resultados: documentos visibles en la tarjeta:", vis, "| texto de la tarjeta:", tarjeta.inner_text().replace("\n", " | ")[:300])
                pg.screenshot(path=os.path.join(EVD, "CP-29_paso3_mis_resultados.png"), full_page=True)
                botones = tarjeta.get_by_role("button").all_inner_texts()
                e.w("  botones en la tarjeta:", botones)
                cand = [x for x in botones if "cp29_" in x]
                if cand:
                    with pg.expect_download(timeout=20000) as d:
                        tarjeta.get_by_role("button", name=cand[0]).first.click()
                    ruta = d.value.path()
                    orig = [x for x in tres if os.path.basename(x) in cand[0]][0]
                    e.w(f"  descarga desde la UI: {d.value.suggested_filename}, {os.path.getsize(ruta)} bytes, SHA-256 igual: {sha(ruta) == sha(orig)}")
            else:
                e.w("PAC_A, Mis Resultados: no aparece la tarjeta del examen CP-29 (¿recarga de CP-25?)")
                pg.screenshot(path=os.path.join(EVD, "CP-29_paso3_mis_resultados.png"), full_page=True)
        else:
            pg.goto(WEB + f"/examenes/{EX}"); pg.wait_for_timeout(3000)
            txt = pg.locator("body").inner_text()
            e.w("MED1, detalle del examen: URL", pg.url[len(WEB):], "| documentos visibles:", {os.path.basename(x): os.path.basename(x) in txt for x in tres})
            pg.screenshot(path=os.path.join(EVD, "CP-29_paso3_detalle_medico.png"), full_page=True)
        c.close()
    b.close()

e.step(4, "límites: cantidad (10) y tamaño (10 MB por archivo), y petición vacía")
lim = [
    ("10 archivos de 100 KB", [pdf(f"cp29_lote_{i:02d}.pdf", 100_000) for i in range(10)], 201),
    ("11 archivos de 100 KB", [pdf(f"cp29_lote_{i:02d}.pdf", 100_000) for i in range(11)], 400),
    ("1 archivo de exactamente 10 MB (10.485.760 bytes)", [pdf("cp29_10mb.pdf", 10 * 1024 * 1024)], 201),
    ("1 archivo de 10 MB + 1 byte", [pdf("cp29_10mb_mas1.pdf", 10 * 1024 * 1024 + 1)], 400),
    ("3 archivos de 9 MB (27 MB en una petición)", [pdf(f"cp29_9mb_{i}.pdf", 9 * 1024 * 1024) for i in range(3)], 201),
]
for nombre, rutas, esp in lim:
    ex = nuevo_examen(TM1, "limite"); r = subir(TM1, ex, rutas)
    e.w(f"{'OK ' if r.status_code == esp else 'NO '} {nombre}: esperado {esp} -> HTTP {r.status_code} en {r.elapsed_s}s | guardados {ndocs(ex)} | {r.text[:120].replace(chr(10), ' ')}")
ex = nuevo_examen(TM1, "vacio"); r = api("POST", "/documentos", token=TM1, data={"examen_medico_id": str(ex), "paciente_id": "1"})
e.w("petición sin archivos:", short(r, 150))

e.step(5, "formatos de RF-4.3 (PDF, DOC, PPT, JPG, PNG) y atomicidad de una petición mixta")
fmts = [("informe.doc", "application/msword"), ("presentacion.ppt", "application/vnd.ms-powerpoint"), ("radiografia.jpg", "image/jpeg"), ("imagen.png", "image/png"), ("resultado_examen.pdf", "application/pdf")]
acept = 0
for nombre, tipo in fmts:
    ex = nuevo_examen(TM1, "formato"); ruta = os.path.join(DAT, nombre)
    r = subir(TM1, ex, [ruta], {ruta: tipo}); acept += r.status_code == 201
    e.w(f"  {nombre} ({tipo}): HTTP {r.status_code} | guardados {ndocs(ex)} | {r.text[:90].replace(chr(10), ' ')}")
e.w(f"formatos de RF-4.3 aceptados: {acept} de 5")
ex = nuevo_examen(TM1, "mixto"); rutas = [tres[0], tres[1], os.path.join(DAT, "radiografia.jpg")]
r = subir(TM1, ex, rutas, {rutas[2]: "image/jpeg"})
e.w(f"2 PDF + 1 JPG en una petición: HTTP {r.status_code} | guardados {ndocs(ex)} (todo o nada) | {r.text[:90].replace(chr(10), ' ')}")
ex = nuevo_examen(TM1, "exe"); rutas = [tres[0], os.path.join(DAT, "script_malicioso.exe")]
r = subir(TM1, ex, rutas, {rutas[1]: "application/pdf"})
e.w(f"1 PDF + 1 .exe declarado como application/pdf: HTTP {r.status_code} | guardados {ndocs(ex)}")

e.step(6, "permisos: el paciente no sube; un médico sube a un examen de otro paciente")
r = subir(TPAC, EX, [tres[0]]); e.w("PAC_A sube a su propio examen:", short(r, 150))
exb = IDS["EX_B1"]; antes = ndocs(exb)
r = subir(TM2, exb, [tres[0]]); e.w(f"MED2 sube con paciente_id 1 a EX_B1 (paciente 11): HTTP {r.status_code} | docs EX_B1 {antes} -> {ndocs(exb)}")

e.step(7, "carga concurrente: 12 subidas simultáneas de 5 PDF de 2 MB (3 médicos) mientras 8 hilos de pacientes descargan")
lote = [pdf(f"cp29_carga_{i}.pdf", 2_097_152) for i in range(5)]
toks = [TM1, TM2, TADM]
exs = [nuevo_examen(toks[i % 3], f"carga {i}") for i in range(12)]
detener = False; desc = []
def descargador(k):
    s = requests.Session()
    while not detener:
        t = time.perf_counter()
        try:
            r = s.get(API + f"/documentos/{IDS['DOC_A1']}", headers={"Authorization": "Bearer " + TPAC}, timeout=60); c = r.status_code; n = len(r.content)
        except Exception:
            c, n = 0, 0
        desc.append((c, n, (time.perf_counter() - t) * 1000))
def subidor(i):
    out = []
    for ronda in range(2):
        t = time.perf_counter(); r = subir(toks[i % 3], exs[i], lote)
        out.append((r.status_code, (time.perf_counter() - t) * 1000))
    return out
t0 = time.time()
with cf.ThreadPoolExecutor(8) as pd:
    futs = [pd.submit(descargador, k) for k in range(8)]
    with cf.ThreadPoolExecutor(12) as pu:
        subs = [x for lst in pu.map(subidor, range(12)) for x in lst]
    detener = True
dur = time.time() - t0
ts = [x[1] for x in subs]; td = [x[2] for x in desc]
e.w(f"subidas: {len(subs)} peticiones ({len(subs) * 5} archivos, {len(subs) * 10} MB) en {dur:.1f} s | códigos {dict((c, sum(1 for x in subs if x[0] == c)) for c in set(x[0] for x in subs))}")
e.w(f"  tiempo por petición: p50 {statistics.median(ts):.0f} ms | p95 {pct(ts, 95):.0f} ms | máx {max(ts):.0f} ms | sobre 10 s (RF-4.4): {sum(x > 10000 for x in ts)}")
e.w(f"descargas simultáneas: {len(desc)} | códigos {dict((c, sum(1 for x in desc if x[0] == c)) for c in set(x[0] for x in desc))} | tamaño correcto {sum(1 for x in desc if x[1] == 2097152)}")
e.w(f"  tiempo por descarga: p50 {statistics.median(td):.0f} ms | p95 {pct(td, 95):.0f} ms | máx {max(td):.0f} ms | sobre 10 s: {sum(x > 10000 for x in td)}")
tot = [ndocs(x) for x in exs]
e.w("documentos guardados por examen (esperado 10 c/u):", tot, "| total", sum(tot), "de", 12 * 10)
r = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.Name}} {{.CPUPerc}} {{.MemUsage}}", "cuidarteplus-backend-et", "cuidarteplus-postgres-et"], capture_output=True, text=True)
e.w("recursos al terminar:", r.stdout.strip().replace("\n", " | "))

e.step(8, "auditoría de las subidas")
e.w(sql(f"select id,usuario_id,accion from auditoria where id>{aud0} and accion ilike 'DOCUMENTOS%' order by id limit 40"))
e.w("fin", time.strftime("%H:%M:%S"))
