"""CP-26, parte automática: flujo principal en Chromium, Edge (canal msedge) y Firefox, en 5 tamaños de ventana.
No incluye Safari, WebKit ni dispositivos reales.
Uso: <python con Playwright> cp26.py [n]     una corrida (evidencia CP-26_corrida<n>.txt y .json)
     <python con Playwright> cp26.py resumen une las corridas 1 a 3 y calcula la mediana (CP-26.txt)
La base se recarga con base.dump antes y después de cada corrida, fuera del tiempo medido."""
import sys, re, statistics, importlib.metadata
from qa import *
from playwright.sync_api import sync_playwright, expect

BROWSERS = [("chromium", "Chromium"), ("msedge", "Edge"), ("firefox", "Firefox")]
VIEWPORTS = [(1920, 1080), (768, 1024), (1024, 768), (375, 812), (360, 800)]
POR_COMBINACION = 17          # verificaciones de una combinación navegador + tamaño si el flujo no se corta
TIMEOUT = 30000
ARCHIVO = "resultado_examen.pdf"
MANUAL = "La parte de Safari y de dispositivos reales (tablet y smartphone) no se ejecutó y sigue manual."


class Abort(Exception):
    pass


class Checks:
    def __init__(s, log):
        s.log = log; s.items = []

    @property
    def total(s):
        return len(s.items)

    @property
    def fallas(s):
        return [x for x in s.items if not x["ok"]]

    def chk(s, nombre, ok, detalle=""):
        s.items.append({"nombre": nombre, "ok": bool(ok), "detalle": detalle})
        s.log(("  [OK]    " if ok else "  [FALLA] ") + nombre + (": " + detalle if detalle else ""))
        return bool(ok)

    def run(s, nombre, fn):
        """Verificación de un paso del flujo: si fn lanza una excepción, falla y corta el flujo."""
        try:
            detalle = fn()
        except Exception as ex:
            s.chk(nombre, False, " ".join(str(ex).split())[:300])
            raise Abort() from ex
        s.chk(nombre, True, detalle or "")


def fmt(seconds):
    m, rest = divmod(int(round(seconds * 10)), 600)
    return "%d min %s s" % (m, ("%.1f" % (rest / 10)).replace(".", ","))


def dur(seconds):
    return "%s (%s s)" % (fmt(seconds), ("%.1f" % seconds).replace(".", ","))


def launch(pw, kind):
    if kind == "msedge":
        return pw.chromium.launch(channel="msedge")
    return getattr(pw, kind).launch()


def watch(pg, errores, http=None, usuario=""):
    """Junta los errores de consola y las excepciones no capturadas; aparte, las respuestas HTTP >= 400."""
    def consola(m):
        if m.type == "error":
            errores.append({"tipo": "console.error", "texto": m.text, "recurso": (m.location or {}).get("url", ""), "pantalla": pg.url, "usuario": usuario})
    pg.on("console", consola)
    pg.on("pageerror", lambda ex: errores.append({"tipo": "excepción", "texto": str(ex), "recurso": "", "pantalla": pg.url, "usuario": usuario}))
    if http is not None:
        pg.on("response", lambda r: r.status >= 400 and http.append({"estado": r.status, "metodo": r.request.method, "url": r.url, "pantalla": pg.url, "usuario": usuario}))


def scroll_check(pg):
    d = pg.evaluate("()=>({sw:document.documentElement.scrollWidth, iw:window.innerWidth, cw:document.documentElement.clientWidth})")
    return d["sw"] <= d["iw"], "scrollWidth=%d innerWidth=%d clientWidth=%d" % (d["sw"], d["iw"], d["cw"])


def cerrar(objeto, donde, incidentes, log):
    """Cierra un contexto o navegador. Un error interno al cerrar se anota, pero no aborta la corrida."""
    try:
        objeto.close()
    except Exception as ex:
        texto = "%s: error al cerrar: %s" % (donde, " ".join(str(ex).split())[:300])
        incidentes.append(texto)
        log("  INCIDENTE (no es una verificación):", texto)


def pantalla(pg, ck, kind, tam, nombre):
    """Verifica el scroll horizontal de la pantalla visible y guarda la captura."""
    ok, det = scroll_check(pg)
    ck.chk("sin scroll horizontal en " + nombre, ok, det)
    pg.screenshot(path=os.path.join(EVD, "CP-26_%s_%s_%s.png" % (kind, tam, nombre)), full_page=True, animations="disabled")


def cargada(pg):
    expect(pg.get_by_role("progressbar")).to_have_count(0, timeout=TIMEOUT)


def abrir_login(pg):
    pg.goto(WEB + "/login")
    expect(pg.get_by_role("heading", name="Iniciar Sesión")).to_be_visible(timeout=TIMEOUT)
    expect(pg.get_by_label("Nombre de usuario")).to_be_visible()
    expect(pg.get_by_role("button", name="Entrar")).to_be_visible()


def entrar(pg, user):
    pg.get_by_label("Nombre de usuario").fill(user)
    pg.get_by_label("Contraseña").fill(PW[user])
    pg.get_by_role("button", name="Entrar").click()
    pg.wait_for_url("**/home", timeout=TIMEOUT)
    expect(pg.get_by_role("button", name="Menú de usuario")).to_be_visible(timeout=TIMEOUT)
    cargada(pg)
    return "llegó a /home"


def ir(pg, ancho, etiqueta):
    """Navega por el menú: barra superior desde 900 px de ancho; menú lateral bajo ese ancho."""
    if ancho < 900:
        pg.get_by_role("button", name="Abrir menú de navegación").click()
        pg.get_by_role("navigation", name="Navegación móvil").get_by_role("link", name=etiqueta).click()
        return "por el menú lateral"
    pg.get_by_role("link", name="Ir a " + etiqueta, exact=True).click()
    return "por la barra superior"


def flujo_paciente(pg, ck, kind, tam, ancho, n_examenes, sha_original):
    ck.run("PAC_A: abrir /login", lambda: abrir_login(pg))
    pantalla(pg, ck, kind, tam, "login")
    ck.run("PAC_A: iniciar sesión", lambda: entrar(pg, "paciente"))
    pantalla(pg, ck, kind, tam, "home_paciente")

    def resultados():
        como = ir(pg, ancho, "Mis Resultados")
        expect(pg.get_by_role("heading", name="Mis Resultados Médicos")).to_be_visible(timeout=TIMEOUT)
        expect(pg.locator(".MuiAccordion-root")).to_have_count(n_examenes, timeout=TIMEOUT)
        return "%d exámenes listados (BD: %d), %s" % (n_examenes, n_examenes, como)
    ck.run("PAC_A: abrir Mis Resultados", resultados)
    pantalla(pg, ck, kind, tam, "mis_resultados")

    tarjeta = pg.locator(".MuiAccordion-root").filter(has=pg.locator("button", has_text=ARCHIVO)).first
    boton = tarjeta.get_by_role("button", name=ARCHIVO, exact=True)

    def examen():
        tarjeta.locator(".MuiAccordionSummary-root").click()
        expect(tarjeta.get_by_text("Diagnóstico:")).to_be_visible(timeout=TIMEOUT)
        expect(boton).to_be_visible(timeout=TIMEOUT)
        return "se ven el diagnóstico y el documento " + ARCHIVO
    ck.run("PAC_A: ver un examen", examen)
    pantalla(pg, ck, kind, tam, "examen_abierto")

    def descarga():
        with pg.expect_download(timeout=TIMEOUT) as d:
            boton.click()
        ruta = d.value.path()
        h = sha(ruta)
        if h != sha_original:
            raise AssertionError("SHA-256 distinto del original: " + h)
        return "%s, %d bytes, SHA-256 igual al original" % (d.value.suggested_filename, os.path.getsize(ruta))
    ck.run("PAC_A: descargar un documento", descarga)

    def salir():
        pg.get_by_role("button", name="Menú de usuario").click()
        pg.get_by_role("menuitem", name="Cerrar sesión").click()
        pg.wait_for_url("**/login", timeout=TIMEOUT)
        expect(pg.get_by_role("button", name="Entrar")).to_be_visible(timeout=TIMEOUT)
        if pg.evaluate("()=>localStorage.getItem('token')") is not None:
            raise AssertionError("el token sigue en localStorage")
        return "volvió a /login sin token en localStorage"
    ck.run("PAC_A: cerrar sesión", salir)


def flujo_medico(pg, ck, kind, tam, ancho):
    def sesion():
        abrir_login(pg)
        return entrar(pg, "qa_medico1")
    ck.run("MED1: iniciar sesión", sesion)
    pantalla(pg, ck, kind, tam, "home_medico")

    def pacientes():
        como = ir(pg, ancho, "Pacientes")
        expect(pg.get_by_role("heading", name="Gestión de Pacientes")).to_be_visible(timeout=TIMEOUT)
        # ETB: la pantalla ya no lista pacientes; se busca por RUT (RF-2.2 de la ERS v2.0)
        pg.get_by_label("Buscar por RUT").fill("11.111.111-1")
        pg.get_by_role("button", name="Buscar").click()
        expect(pg.get_by_text("Información del Paciente")).to_be_visible(timeout=TIMEOUT)
        expect(pg.get_by_text("11111111-1").first).to_be_visible(timeout=TIMEOUT)
        return "búsqueda por RUT 11.111.111-1 muestra la ficha del paciente, %s" % como
    ck.run("MED1: abrir Pacientes", pacientes)
    pantalla(pg, ck, kind, tam, "pacientes")

    def formulario():
        pg.get_by_role("button", name="Registrar Paciente", exact=True).first.click()
        expect(pg.locator("input[name=rut]")).to_be_editable(timeout=TIMEOUT)
        expect(pg.locator("input[name=primer_nombre]")).to_be_editable()
        expect(pg.locator("button[type=submit]")).to_be_visible()
        return "RUT y Primer Nombre editables, botón de envío visible (no se envió)"
    ck.run("MED1: abrir el formulario de registro de paciente", formulario)
    pantalla(pg, ck, kind, tam, "registro_paciente")


def combinacion(b, e, kind, w, h, n_examenes, sha_original, incidentes):
    tam = "%dx%d" % (w, h)
    e.w("\n-- %s %s" % (kind, tam))
    ck = Checks(e.w); errores = []; http = []
    for usuario, flujo in (("PAC_A", lambda p: flujo_paciente(p, ck, kind, tam, w, n_examenes, sha_original)),
                           ("MED1", lambda p: flujo_medico(p, ck, kind, tam, w))):
        c = b.new_context(viewport={"width": w, "height": h}, accept_downloads=True)
        pg = c.new_page(); watch(pg, errores, http, usuario)
        try:
            flujo(pg)
        except Abort:
            e.w("  flujo de %s cortado: los pasos siguientes no se ejecutaron" % usuario)
            try:
                pg.screenshot(path=os.path.join(EVD, "CP-26_%s_%s_fallo_%s.png" % (kind, tam, usuario)), full_page=True)
            except Exception as ex:
                e.w("  sin captura del fallo:", str(ex)[:150])
        except Exception as ex:
            ck.chk("%s: error al verificar una pantalla" % usuario, False, " ".join(str(ex).split())[:300])
        finally:
            cerrar(c, "%s %s %s" % (kind, tam, usuario), incidentes, e.w)
    ck.chk("sin errores de consola ni excepciones no capturadas", not errores, "%d registrado(s)" % len(errores))
    for x in errores:
        e.w("    consola:", x["usuario"], x["tipo"], "| pantalla", x["pantalla"], "| recurso", x["recurso"] or "-", "|", x["texto"][:300])
    for x in http:
        e.w("    http   :", x["usuario"], x["estado"], x["metodo"], x["url"], "| pantalla", x["pantalla"])
    return ck, errores, http


def db_snapshot():
    out = {}
    for t in ["auditoria", "documentos_examen", "examen_medico", "pacientes", "roles", "tipo_examen_medico", "usuario_roles", "usuarios"]:
        fila = sql("select count(*), md5(coalesce(string_agg(t::text, '|' order by t::text), '')) from %s t" % t).split("\n")[2]
        n, h = [x.strip() for x in fila.split("|")]
        out[t] = (int(n), h)
    return out


def recargar():
    codigo, err = restore()
    if codigo != 0:
        raise SystemExit("No se pudo restaurar base.dump: %s" % err)


def corrida(n):
    sufijo = "_corrida%s" % n if n else "_corrida0"
    e = Ev("CP-26" + sufijo)
    pw_ver = importlib.metadata.version("playwright")
    e.w("CP-26 (parte automática), corrida %s," % (n or "suelta"), time.strftime("%Y-%m-%d %H:%M:%S"))
    e.w("Playwright", pw_ver, "| Python", sys.version.split()[0], "| navegadores sin interfaz (headless), solo se cambia el tamaño de la ventana")
    e.step(0, "preparación (fuera del tiempo medido): API y web arriba, base recargada")
    e.w("WEB /login:", requests.get(WEB + "/login", timeout=10).status_code)
    recargar()
    e.w("API login PAC_A y MED1:", bool(login("paciente")), bool(login("qa_medico1")))
    recargar()
    antes = db_snapshot()
    ultimo_audit = int(sql("select coalesce(max(id),0) from auditoria").split("\n")[2])
    n_examenes = int(sql("select count(*) from examen_medico where paciente_id=1").split("\n")[2])
    sha_original = sha(os.path.join(DAT, ARCHIVO))
    e.w("exámenes de PAC_A en la BD:", n_examenes, "| filas por tabla:", {k: v[0] for k, v in antes.items()})

    datos = {"corrida": n, "inicio": time.strftime("%Y-%m-%d %H:%M:%S"), "playwright": pw_ver, "navegadores": {}, "combinaciones": [], "no_medidos": [], "incidentes": []}
    e.step(1, "recorrido en cada navegador y tamaño de ventana")
    instalacion = 0.0
    with sync_playwright() as pw:
        t0 = time.perf_counter()
        for kind, nombre in BROWSERS:
            tb = time.perf_counter()
            try:
                b = launch(pw, kind)
            except Exception as ex:
                if kind == "msedge":
                    e.w("Edge no abrió; se intenta 'playwright install msedge':", str(ex)[:200])
                    ti = time.perf_counter()
                    subprocess.run([sys.executable, "-m", "playwright", "install", "msedge"])
                    instalacion += time.perf_counter() - ti
                    tb = time.perf_counter()
                try:
                    b = launch(pw, kind)
                except Exception as ex2:
                    e.w("%s NO SE MIDIÓ: no se pudo abrir: %s" % (nombre, str(ex2)[:300]))
                    datos["no_medidos"].append(nombre)
                    continue
            version = b.version
            e.w("\n=== %s %s ===" % (nombre, version))
            for w, h in VIEWPORTS:
                tv = time.perf_counter()
                ck, errores, http = combinacion(b, e, kind, w, h, n_examenes, sha_original, datos["incidentes"])
                seg = time.perf_counter() - tv
                e.w("  %s %dx%d: %d verificaciones, %d fallidas, %s" % (nombre, w, h, ck.total, len(ck.fallas), dur(seg)))
                datos["combinaciones"].append({"navegador": nombre, "tamano": "%dx%d" % (w, h), "segundos": seg,
                                               "verificaciones": ck.items, "consola": errores, "http": http})
            cerrar(b, nombre, datos["incidentes"], e.w)
            datos["navegadores"][nombre] = {"version": version, "segundos": time.perf_counter() - tb}
            e.w("=== %s: %s ===" % (nombre, dur(datos["navegadores"][nombre]["segundos"])))
        todas = [v for c in datos["combinaciones"] for v in c["verificaciones"]]
        datos["verificaciones"] = len(todas)
        datos["fallidas"] = sum(not v["ok"] for v in todas)
        datos["previstas"] = POR_COMBINACION * len(datos["combinaciones"])
        e.w("\nVerificaciones ejecutadas: %d (previstas %d) | correctas: %d | fallidas: %d" % (len(todas), datos["previstas"], len(todas) - datos["fallidas"], datos["fallidas"]))
        total = time.perf_counter() - t0 - instalacion
    datos["segundos"] = total
    e.w("TIEMPO TOTAL de la corrida: " + dur(total))

    e.step(2, "datos que dejó el flujo en la base y recarga (fuera del tiempo medido)")
    despues = db_snapshot()
    cambios = {t: (antes[t][0], despues[t][0]) for t in antes if antes[t] != despues[t]}
    e.w("tablas con cambios (filas antes, después):", cambios or "ninguna")
    e.w("filas nuevas de auditoría por usuario y acción:")
    e.w(sql("select usuario_id, regexp_replace(accion, ':.*', '') as accion, count(*) from auditoria where id > %d group by 1,2 order by 1,2" % ultimo_audit))
    recargar()
    final = db_snapshot()
    datos["cambios_bd"] = cambios
    datos["bd_restaurada"] = final == antes
    e.w("base recargada con base.dump; todas las tablas iguales al estado inicial:", final == antes)
    e.w("\n" + MANUAL)
    json.dump(datos, open(os.path.join(EVD, "CP-26%s.json" % sufijo), "w", encoding="utf8"), ensure_ascii=False, indent=1)


def resumen():
    e = Ev("CP-26")
    e.w("CP-26 (parte automática), resumen de 3 corridas,", time.strftime("%Y-%m-%d %H:%M"))
    runs = []
    for n in (1, 2, 3):
        ruta = os.path.join(EVD, "CP-26_corrida%d.json" % n)
        if os.path.exists(ruta):
            runs.append(json.load(open(ruta, encoding="utf8")))
        else:
            e.w("Corrida %d: SIN RESULTADO (no terminó o no se ejecutó)" % n)
    if not runs:
        raise SystemExit(1)
    e.step(1, "versiones")
    e.w("Playwright", sorted({r["playwright"] for r in runs}))
    for _, nombre in BROWSERS:
        v = sorted({r["navegadores"][nombre]["version"] for r in runs if nombre in r["navegadores"]})
        e.w(nombre, v if v else "NO SE MIDIÓ")
    e.step(2, "tiempo total por corrida y mediana")
    for r in runs:
        e.w("Corrida %s (inicio %s): %s | verificaciones %d de %d previstas | fallidas %d | base restaurada: %s" % (
            r["corrida"], r["inicio"], dur(r["segundos"]), r["verificaciones"], r["previstas"], r["fallidas"], r["bd_restaurada"]))
    if len(runs) == 3:
        e.w("MEDIANA (valor oficial): " + dur(statistics.median(r["segundos"] for r in runs)))
    else:
        e.w("Sin mediana oficial: solo hay %d de 3 corridas" % len(runs))
    for r in runs:
        for x in r.get("incidentes", []):
            e.w("Incidente en la corrida %s: %s" % (r["corrida"], x))
    e.w("Incidentes al cerrar navegadores en estas corridas:", sum(len(r.get("incidentes", [])) for r in runs))
    nota = os.path.join(EVD, "CP-26_intento1_nota.txt")
    if os.path.exists(nota):
        e.w("\n" + open(nota, encoding="utf8").read().strip())
    e.step(3, "tiempo por navegador y por tamaño (corridas, mediana)")
    for _, nombre in BROWSERS:
        s = [r["navegadores"][nombre]["segundos"] for r in runs if nombre in r["navegadores"]]
        if s:
            e.w("%s: %s | mediana %s" % (nombre, " / ".join("%.1f" % x for x in s), dur(statistics.median(s))))
    claves = [(c["navegador"], c["tamano"]) for c in runs[0]["combinaciones"]]
    e.step(4, "resultado por navegador y tamaño")
    for nav, tam in claves:
        cs = [c for r in runs for c in r["combinaciones"] if (c["navegador"], c["tamano"]) == (nav, tam)]
        s = [c["segundos"] for c in cs]
        fallas = {}
        for c in cs:
            for v in c["verificaciones"]:
                if not v["ok"]:
                    fallas.setdefault((v["nombre"], v["detalle"]), []).append(1)
        e.w("%s %s | verificaciones %s | fallidas %s | segundos %s (mediana %.1f)" % (
            nav, tam, "/".join(str(len(c["verificaciones"])) for c in cs),
            "/".join(str(sum(not v["ok"] for v in c["verificaciones"])) for c in cs),
            " / ".join("%.1f" % x for x in s), statistics.median(s)))
        for (nombre, det), veces in fallas.items():
            e.w("    FALLA en %d de %d corridas: %s: %s" % (len(veces), len(cs), nombre, det))
    e.step(5, "errores de consola por navegador (suma de las corridas)")
    for _, nombre in BROWSERS:
        grupos = {}
        for r in runs:
            for c in r["combinaciones"]:
                if c["navegador"] == nombre:
                    for x in c["consola"]:
                        k = (x["usuario"], x["tipo"], x["texto"][:300], x["recurso"])
                        grupos[k] = grupos.get(k, 0) + 1
        e.w("%s: %d error(es)" % (nombre, sum(grupos.values())))
        for (usuario, tipo, texto, recurso), veces in grupos.items():
            e.w("    %d x | %s | %s | %s | recurso %s" % (veces, usuario, tipo, texto, recurso or "-"))
    e.w("\n" + MANUAL)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    resumen() if arg == "resumen" else corrida(arg)
