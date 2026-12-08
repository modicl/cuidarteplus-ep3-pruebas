"""CP-28 (nuevo, ERS v2.0 RF-2.2): buscar paciente por RUT.
Funcional por API y por UI, validación de entrada, auditoría, carga concurrente y enumeración de RUT.
Se puede ejecutar en paralelo con CP-25 (carga de fondo); crea sus propios datos con RUT únicos."""
from qa import *
import random, statistics, concurrent.futures as cf
from playwright.sync_api import sync_playwright


def dv(n):
    s, m = 0, 2
    for d in reversed(str(n)):
        s += int(d) * m; m = 2 if m == 7 else m + 1
    r = 11 - s % 11
    return "0" if r == 11 else "K" if r == 10 else str(r)


def con_puntos(n):
    return f"{n:,}".replace(",", ".") + "-" + dv(n)


def sin_puntos(n):
    return f"{n}-{dv(n)}"


def pct(v, p):
    v = sorted(v); return v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))]


e = Ev("CP-28"); e.w("CP-28 buscar paciente por RUT (RF-2.2, ERS v2.0)", time.strftime("%Y-%m-%d %H:%M:%S"))
e.w("Ejecución concurrente con CP-25 (k6 en curso): los tiempos incluyen esa carga de fondo.")
TADM, TM1, TPAC = login("admin"), login("qa_medico1"), login("paciente")
random.seed(time.time())
N = random.randint(30_000_000, 39_000_000)
RUT = con_puntos(N)

def asegurar(motivo):
    """CP-25 restaura su base antes de cada parte: si la ficha desapareció, se vuelve a crear y se deja constancia."""
    if api("GET", "/pacientes/buscar/rut/" + RUT, token=TADM).status_code == 200:
        return
    if motivo != "inicial":
        e.w(f"  [aviso] la ficha {RUT} ya no existe antes de: {motivo} (CP-25 recargó su base); se vuelve a crear")
    r = api("POST", "/pacientes", token=TADM, body={"rut": RUT, "primer_nombre": "Busqueda", "apellido_paterno": "Prueba", "apellido_materno": "Rf",
                                                     "fecha_nacimiento": "1975-06-15", "sexo": "F", "email": f"busq{N}@example.com", "telefono": "+56977776666"})
    e.w("  alta:", short(r, 200))
    if r.status_code == 201:
        ex = api("POST", "/examenes", token=TM1, body={"tipo_examen_medico_id": 1, "paciente_id": int(r.json()["id"]), "diagnosis": "Dato CP-28"})
        e.w("  examen del paciente:", short(ex, 150))


e.step(1, "precondición: paciente propio con RUT único")
asegurar("inicial")

e.step(2, "búsqueda funcional por API")
asegurar("paso 2")
aud0 = sql("select coalesce(max(id),0) from auditoria").split("\n")[2].strip()
casos = [
    ("MED1, existente, con puntos", TM1, RUT, 200),
    ("MED1, existente, sin puntos", TM1, sin_puntos(N), 200),
    ("ADM, existente, con puntos", TADM, RUT, 200),
    ("MED1, paciente semilla 11.111.111-1", TM1, "11.111.111-1", 200),
    ("MED1, inexistente con DV válido", TM1, con_puntos(N + 1), 404),
    ("MED1, mismo número con DV incorrecto", TM1, sin_puntos(N)[:-1] + ("1" if dv(N) != "1" else "2"), 404),
    ("PAC, existente", TPAC, RUT, 403),
    ("sin token, existente", None, RUT, 401),
    ("token alterado, existente", TM1[:-3] + "abc", RUT, 401),
]
ok = 0
for nombre, tok, rut, esp in casos:
    r = api("GET", "/pacientes/buscar/rut/" + requests.utils.quote(rut, safe=""), token=tok)
    bien = r.status_code == esp; ok += bien
    e.w(f"{'OK  ' if bien else 'NO  '} {nombre} ({rut}): esperado {esp} -> {short(r, 160)}")
e.w(f"casos funcionales que cumplen: {ok} de {len(casos)}")
r = api("GET", "/pacientes/buscar/rut/" + RUT, token=TM1)
if r.status_code == 200:
    e.w("campos devueltos por la búsqueda:", sorted(r.json().keys()))
    e.w("¿incluye exámenes o diagnósticos? ", any(k in r.json() for k in ("examenes", "diagnosis")))

e.step(3, "validación de entrada (esperado 400, o al menos 404 sin error interno)")
malos = [("vacío", " "), ("letras", "ABC"), ("solo número", str(N)), ("SQL", "1' OR '1'='1"), ("XSS", "<script>alert(1)</script>"),
         ("recorrido de ruta", "..%2F..%2Fetc%2Fpasswd"), ("muy largo (2000)", "1" * 2000), ("unicode", "１１.１１１.１１１-１"), ("comodín", "%")]
v400 = v500 = 0
for nombre, val in malos:
    try:
        r = api("GET", "/pacientes/buscar/rut/" + (val if "%" in val and nombre != "comodín" else requests.utils.quote(val, safe="")), token=TM1)
        v400 += r.status_code == 400; v500 += r.status_code >= 500
        e.w(f"  {nombre}: {short(r, 150)}")
    except Exception as ex_:
        e.w(f"  {nombre}: excepción {ex_}")
e.w(f"entradas inválidas con 400: {v400} de {len(malos)}; con 5xx: {v500}")

e.step(4, "auditoría de las búsquedas")
e.w(sql(f"select id,usuario_id,accion from auditoria where id>{aud0} order by id"))
nb = sql(f"select count(*) from auditoria where id>{aud0} and (accion ilike '%busc%' or accion ilike '%consult%' or accion ilike '%rut%')").split("\n")[2].strip()
e.w("registros de búsqueda en la auditoría:", nb)

e.step(5, "UI: médico, administrador y paciente")
with sync_playwright() as p:
    b = p.chromium.launch()
    for usuario in ("qa_medico1", "admin", "paciente"):
        asegurar("paso 5, " + usuario)
        pg = b.new_page(viewport={"width": 1400, "height": 1000})
        t0 = time.time()
        pg.goto(WEB + "/login"); pg.get_by_label("Nombre de usuario").fill(usuario); pg.get_by_label("Contraseña").fill(PW[usuario])
        pg.get_by_role("button", name="Entrar").click(); pg.wait_for_url("**/home", timeout=20000)
        pg.goto(WEB + "/pacientes"); pg.get_by_label("Buscar por RUT").wait_for(timeout=20000)
        resp = []
        pg.on("response", lambda r: resp.append((r.status, r.url)) if "buscar/rut" in r.url else None)
        pg.get_by_label("Buscar por RUT").fill(RUT); pg.get_by_role("button", name="Buscar").click()
        try:
            pg.get_by_text("Información del Paciente").wait_for(timeout=10000)
            ficha = pg.locator("text=Información del Paciente").locator("xpath=ancestor::div[contains(@class,'MuiBox-root')][1]").inner_text().replace("\n", " | ")
            e.w(f"{usuario}: ficha encontrada en {time.time() - t0:.1f} s desde el login | {ficha[:220]}")
        except Exception:
            pg.wait_for_timeout(2000)
            e.w(f"{usuario}: sin ficha | alertas: {pg.locator('[role=alert]').all_inner_texts()} | toasts: {pg.locator('[data-sonner-toast]').all_inner_texts()}")
        e.w(f"  respuestas de la API: {resp}")
        pg.screenshot(path=os.path.join(EVD, f"CP-28_paso5_{usuario}_existente.png"), full_page=True)
        if usuario != "paciente":
            pg.get_by_label("Buscar por RUT").fill(con_puntos(N + 1)); pg.get_by_role("button", name="Buscar").click(); pg.wait_for_timeout(2500)
            e.w(f"  {usuario}, RUT inexistente {con_puntos(N + 1)}: {pg.locator('[role=alert]').all_inner_texts()}")
            boton = pg.get_by_role("button", name="Registrar Nuevo Paciente")
            if boton.count():
                boton.click(); pg.wait_for_timeout(1000)
                e.w(f"  'Registrar Nuevo Paciente' abre el formulario con RUT precargado: {pg.input_value('input[name=rut]')}")
            pg.screenshot(path=os.path.join(EVD, f"CP-28_paso5_{usuario}_inexistente.png"), full_page=True)
            pg.goto(WEB + "/pacientes"); pg.get_by_label("Buscar por RUT").wait_for(timeout=20000)
            pg.get_by_label("Buscar por RUT").fill("ABC"); pg.get_by_role("button", name="Buscar").click(); pg.wait_for_timeout(2500)
            e.w(f"  {usuario}, RUT inválido 'ABC': alertas {pg.locator('[role=alert]').all_inner_texts()} toasts {pg.locator('[data-sonner-toast]').all_inner_texts()}")
        pg.close()
    b.close()

e.step(6, "carga concurrente: 20 usuarios simultáneos, 25 búsquedas cada uno (médicos y admin; existentes e inexistentes)")
toks = [TM1, login("qa_medico2"), TADM]
ruts = [RUT, "11.111.111-1", con_puntos(N + 2), con_puntos(N + 3)]
def usuario(i):
    out = []
    s = requests.Session()
    for k in range(25):
        rut = ruts[(i + k) % len(ruts)]
        t = time.perf_counter()
        try:
            r = s.get(API + "/pacientes/buscar/rut/" + rut, headers={"Authorization": "Bearer " + toks[i % 3]}, timeout=30); c = r.status_code
        except Exception:
            c = 0
        out.append((rut, c, (time.perf_counter() - t) * 1000))
    return out
asegurar("paso 6")
t0 = time.time()
with cf.ThreadPoolExecutor(20) as px:
    res = [x for lst in px.map(usuario, range(20)) for x in lst]
dur = time.time() - t0
lat = [x[2] for x in res]
esperado = {RUT: 200, "11.111.111-1": 200}
mal = [x for x in res if x[1] != esperado.get(x[0], 404)]
e.w(f"{len(res)} búsquedas en {dur:.1f} s ({len(res) / dur:.0f}/s) | p50 {statistics.median(lat):.0f} ms | p95 {pct(lat, 95):.0f} ms | máx {max(lat):.0f} ms")
e.w(f"respuestas con código distinto del esperado: {len(mal)}", mal[:5])
e.w("códigos:", {c: sum(1 for x in res if x[1] == c) for c in sorted(set(x[1] for x in res))})

e.step(7, "enumeración: 300 RUT consecutivos sin límite de intentos (un usuario médico)")
s = requests.Session(); cods = []; t0 = time.time()
for k in range(300):
    n = 11_111_000 + k
    r = s.get(API + "/pacientes/buscar/rut/" + sin_puntos(n), headers={"Authorization": "Bearer " + TM1}, timeout=30)
    cods.append((sin_puntos(n), r.status_code))
dur = time.time() - t0
e.w(f"300 consultas en {dur:.1f} s | 429 recibidos: {sum(c == 429 for _, c in cods)} | encontrados (200): {[r for r, c in cods if c == 200]}")
e.w("Retry-After / RateLimit en la última respuesta:", {k: v for k, v in r.headers.items() if "rate" in k.lower() or "retry" in k.lower()})
e.w("fin", time.strftime("%H:%M:%S"))
