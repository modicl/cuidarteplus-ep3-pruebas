"""CP-27, parte A (accesibilidad automática): axe-core, Lighthouse (categoría Accesibilidad, perfil de escritorio),
menor tamaño de fuente, controles menores de 44 x 44 px y atributo lang, por pantalla.
No incluye las partes B (teclado, zoom, ayuda, mensajes de error), C (participantes y SUS) ni D (NFR-USAB-4): son manuales.

Uso (<python> = python del venv qa-browsers/pw1641):
  <python> cp27.py preparar   recarga base.dump (precondición, fuera del tiempo medido)
  <python> cp27.py <n>        una corrida medida (evidencia con sufijo _corrida<n>)
  <python> cp27.py resumen    une las corridas 1 a 3: CP-27.txt, CP-27_tiempos.json, axe_cp27.json y lighthouse_cp27.json
Antes de empezar: docker-compose up -d en la raíz del repositorio."""
import time

T0 = time.perf_counter()  # inicio del tiempo medido: arranque del script

import base64, importlib.metadata, json, os, shutil, socket, statistics, subprocess, sys, tempfile
from qa import *

HOME = os.path.expanduser("~")
QAB = os.path.join(HOME, "qa-browsers")
QALH = os.environ.get("QA_LIGHTHOUSE", os.path.join(HOME, "qa-lighthouse"))  # npm: lighthouse y axe-core
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(QAB, "br_pw1641"))

VERSIONES = {"python": "3.13.11", "playwright": "1.64.1", "chromium": "156.0.8078.4", "lighthouse": "13.5.0", "axe-core": "4.14.0"}
AXE_JS = os.path.join(QALH, "node_modules", "axe-core", "axe.min.js")
LH_CLI = os.path.join(QALH, "node_modules", "lighthouse", "cli", "index.js")
AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21aa"]
VENTANA = {"width": 1280, "height": 900}
TIMEOUT = 60000
ASENTAR_MS = 1000
UMBRAL_LH, UMBRAL_FUENTE, UMBRAL_CONTROL = 90, 12.0, 44
EX_A1 = IDS["EX_A1"]
CUENTAS = {None: "sin sesión", "paciente": "PAC_A", "qa_medico1": "MED1"}
# (nombre, ruta, usuario, con axe, texto que identifica la pantalla)
PANTALLAS = [
    ("login", "/login", None, True, "Iniciar Sesión"),
    ("registro", "/registro", None, True, "Registr"),
    ("home", "/home", "paciente", True, "Bienvenid"),
    ("examenes", "/examenes", "paciente", True, "Mis Exámenes Médicos"),
    ("examen_detalle", "/examenes/" + EX_A1, "paciente", True, "Diagnóstico"),
    ("mis_resultados", "/mis-resultados", "paciente", True, "Mis Resultados"),
    ("ayuda", "/ayuda", "paciente", True, "Ayuda"),
    ("pacientes", "/pacientes", "qa_medico1", True, "Gestión de Pacientes"),
    ("pacientes_nuevo", "/pacientes/nuevo", "qa_medico1", False, "Paciente"),
    # ETB: el paciente ya no llega al detalle (HTTP 500, ver CP-04); se mide además la misma vista abierta por el médico
    ("examen_detalle_medico", "/examenes/" + EX_A1, "qa_medico1", True, "Detalle del Examen"),
]
MANUAL = "Las partes B (teclado, zoom, ayuda, mensajes de error), C (5 participantes, T1 a T4 y SUS) y D (NFR-USAB-4) no se ejecutaron: son manuales."

MEDIR = """()=>{
 const sx=scrollX, sy=scrollY;
 const fuera=r=>r.right+sx<=0||r.bottom+sy<=0;
 const corto=s=>(s||'').replace(/\\s+/g,' ').trim().slice(0,60);
 const escala=el=>{let k=1;for(let n=el;n&&n.nodeType===1;n=n.parentElement){const t=getComputedStyle(n).transform;if(t&&t!=='none'){const m=new DOMMatrixReadOnly(t);k*=Math.hypot(m.c,m.d)}}return k};
 const textos=[];
 const anotar=(el,texto)=>{const px=parseFloat(getComputedStyle(el).fontSize);textos.push({px:px,efectivo:Math.round(px*escala(el)*100)/100,tag:el.tagName.toLowerCase(),texto:corto(texto)})};
 const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
 while(n=w.nextNode()){
  if(!n.textContent.replace(/[\\s\\u200b]/g,''))continue;
  const p=n.parentElement;
  if(!p||p.closest('script,style,noscript,select,textarea,svg title'))continue;
  if(!p.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}))continue;
  const rg=document.createRange();rg.selectNodeContents(n);const r=rg.getBoundingClientRect();const pr=p.getBoundingClientRect();
  if(r.width<=1||r.height<=1||(pr.width<=1&&pr.height<=1)||fuera(r))continue;
  anotar(p,n.textContent);
 }
 for(const el of document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=file]),textarea,select')){
  const t=el.value||el.placeholder;const r=el.getBoundingClientRect();
  if(t&&r.width>1&&r.height>1&&!fuera(r)&&el.checkVisibility({checkOpacity:true,checkVisibilityCSS:true})&&!el.closest('[aria-hidden="true"]'))anotar(el,el.type==='password'?'(campo)':t);
 }
 const sel='a[href],area[href],button,input:not([type=hidden]),select,textarea,[role=button],[role=link],[role=tab],[role=menuitem],[role=checkbox],[role=radio],[role=switch],[role=combobox],[role=textbox],[contenteditable=""],[contenteditable="true"]';
 const controles=[];
 for(const el of document.querySelectorAll(sel)){
  if(el.closest('[aria-hidden="true"],[inert]'))continue;
  const marca=el.matches('input[type=checkbox],input[type=radio],input[type=file]');
  if(!(marca?el.parentElement:el).checkVisibility({checkOpacity:true,checkVisibilityCSS:true}))continue;
  const r=el.getBoundingClientRect();
  if(r.width<=1||r.height<=1||fuera(r))continue;
  const tag=el.tagName.toLowerCase(), rol=el.getAttribute('role'), tipoInput=(el.getAttribute('type')||'').toLowerCase();
  let clase='boton';
  if(tag==='a'||tag==='area'||rol==='link')clase='enlace';
  else if(['select','textarea'].includes(tag)||['combobox','textbox','checkbox','radio','switch'].includes(rol)||el.isContentEditable||(tag==='input'&&!['button','submit','reset','image'].includes(tipoInput)))clase='campo';
  const nombre=corto(el.getAttribute('aria-label')||el.innerText||el.getAttribute('title')||el.getAttribute('name')||el.getAttribute('placeholder')||el.querySelector('img')?.alt);
  const c={clase:clase,tag:tag,rol:rol,nombre:nombre,ancho:Math.round(r.width*100)/100,alto:Math.round(r.height*100)/100};
  const caja=clase==='campo'&&el.closest('.MuiInputBase-root');  // dato informativo: no cambia el conteo
  if(caja){const q=caja.getBoundingClientRect();c.caja_ancho=Math.round(q.width*100)/100;c.caja_alto=Math.round(q.height*100)/100}
  controles.push(c);
 }
 return {lang:document.documentElement.getAttribute('lang'),textos:textos,controles:controles};
}"""


def num(x, d=1):
    return ("%.*f" % (d, x)).replace(".", ",")


def px(x):
    return ("%g" % x).replace(".", ",")


def fmt(seconds):
    """«Y,Y s» bajo un minuto; «X min Y,Y s» desde un minuto."""
    m, rest = divmod(int(round(seconds * 10)), 600)
    return "%d min %s s" % (m, num(rest / 10)) if m else "%s s" % num(rest / 10)


def ruta_ev(nombre):
    return os.path.join(EVD, nombre)


def guardar(nombre, datos):
    with open(ruta_ev(nombre), "w", encoding="utf8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)


def puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def version_npm(paquete):
    return json.load(open(os.path.join(QALH, "node_modules", paquete, "package.json"), encoding="utf8"))["version"]


def versiones():
    v = {"python": sys.version.split()[0], "playwright": importlib.metadata.version("playwright"),
         "lighthouse": version_npm("lighthouse"), "axe-core": version_npm("axe-core"),
         "node": subprocess.run(["node", "-v"], capture_output=True, text=True).stdout.strip()}
    malas = ["%s %s (se exige %s)" % (k, v[k], VERSIONES[k]) for k in v if k in VERSIONES and v[k] != VERSIONES[k]]
    if malas:
        raise SystemExit("Versiones distintas de las fijadas: " + "; ".join(malas))
    return v


def iniciar_sesion(pg, usuario):
    pg.goto(WEB + "/login")
    pg.evaluate("()=>localStorage.clear()")
    pg.goto(WEB + "/login")
    pg.get_by_label("Nombre de usuario").fill(usuario)
    pg.get_by_label("Contraseña").fill(PW[usuario])
    pg.get_by_role("button", name="Entrar").click()
    pg.wait_for_url("**/home", timeout=TIMEOUT)
    sesion = pg.evaluate("()=>({token:!!localStorage.getItem('token'),user:JSON.parse(localStorage.getItem('user'))})")
    if not sesion["token"] or sesion["user"]["nombreUsuario"] != usuario:
        raise RuntimeError("la sesión de %s no quedó en localStorage" % usuario)
    esperar_carga(pg)
    return sesion["user"].get("rolNombre")


def esperar_carga(pg):
    pg.wait_for_load_state("networkidle", timeout=TIMEOUT)
    pg.wait_for_function("()=>!document.querySelector('[role=progressbar]')&&!/Cargando/.test(document.body.innerText)", timeout=TIMEOUT)
    pg.evaluate("async()=>{await document.fonts.ready}")
    pg.wait_for_timeout(ASENTAR_MS)


def correr_axe(pg):
    pg.add_script_tag(path=AXE_JS)
    return pg.evaluate("async tags=>await axe.run(document,{runOnly:{type:'tag',values:tags}})", AXE_TAGS)


def resumir_axe(r):
    por_impacto = {}
    for v in r["violations"]:
        g = por_impacto.setdefault(v["impact"] or "sin impacto", {"reglas": [], "nodos": 0})
        g["reglas"].append({"id": v["id"], "nodos": len(v["nodes"])})
        g["nodos"] += len(v["nodes"])
    contraste = []
    for v in r["violations"]:
        if v["id"] == "color-contrast":
            for nodo in v["nodes"]:
                d = (nodo["any"] or [{}])[0].get("data") or {}
                contraste.append({"selector": " ".join(str(t) for t in nodo["target"]), "razon": d.get("contrastRatio"), "exigida": d.get("expectedContrastRatio"),
                                  "texto": d.get("fgColor"), "fondo": d.get("bgColor"), "fuente": d.get("fontSize")})
    return {"por_impacto": por_impacto, "contraste_fallas": contraste,
            "contraste_sin_determinar": sum(len(v["nodes"]) for v in r["incomplete"] if v["id"] == "color-contrast"),
            "incompletas": [{"id": v["id"], "nodos": len(v["nodes"])} for v in r["incomplete"]]}


def correr_lighthouse(url, puerto, carpeta, nombre):
    salida = os.path.join(carpeta, nombre + ".json")
    r = subprocess.run(["node", LH_CLI, url, "--port=%d" % puerto, "--preset=desktop", "--only-categories=accessibility",
                        "--disable-storage-reset", "--output=json", "--output-path=" + salida, "--quiet"],
                       capture_output=True, text=True, encoding="utf8", errors="replace", timeout=180)
    if r.returncode != 0 or not os.path.exists(salida):
        raise RuntimeError("Lighthouse terminó con código %s: %s" % (r.returncode, (r.stderr or r.stdout)[-600:]))
    lhr = json.load(open(salida, encoding="utf8"))
    if lhr.get("runtimeError"):
        raise RuntimeError("Lighthouse: %s" % lhr["runtimeError"])
    return lhr


def resumir_lighthouse(lhr, url):
    cat = lhr["categories"]["accessibility"]
    fallas = []
    for ref in cat["auditRefs"]:
        a = lhr["audits"][ref["id"]]
        if ref["weight"] and a["score"] is not None and a["score"] < 1:
            fallas.append({"id": ref["id"], "peso": ref["weight"], "elementos": len((a.get("details") or {}).get("items", []))})
    final = lhr.get("finalDisplayedUrl") or lhr.get("finalUrl")
    return {"puntaje": None if cat["score"] is None else int(round(cat["score"] * 100)), "url_final": final,
            "en_la_pantalla_pedida": final.rstrip("/") == url.rstrip("/"), "fallas": fallas,
            "emulacion": lhr["configSettings"]["screenEmulation"], "avisos": lhr.get("runWarnings", [])}


def extraer_captura(lhr, nombre):
    """Saca la captura de página completa del JSON de Lighthouse y la deja como imagen aparte."""
    shot = (lhr.get("fullPageScreenshot") or {}).get("screenshot")
    if not shot:
        return None
    archivo = "CP-27_lh_%s.webp" % nombre
    with open(ruta_ev(archivo), "wb") as f:
        f.write(base64.b64decode(shot["data"].split(",", 1)[1]))
    shot["data"] = "ver evidencia/" + archivo
    return archivo


def corrida(n):
    sufijo = "_corrida%s" % n
    e = Ev("CP-27" + sufijo)
    v = versiones()
    e.w("CP-27 parte A, corrida %s, %s" % (n, time.strftime("%Y-%m-%d %H:%M:%S")))
    datos = {"corrida": n, "inicio": time.strftime("%Y-%m-%d %H:%M:%S"), "versiones": v, "pantallas": [], "errores": []}
    axe_out, lh_out = {}, {}
    perfil = tempfile.mkdtemp(prefix="cp27_perfil_")
    temporal = tempfile.mkdtemp(prefix="cp27_lh_")
    puerto = puerto_libre()
    inicio = {}
    from playwright.sync_api import sync_playwright
    try:
        with sync_playwright() as p:
            t = time.perf_counter()
            ctx = p.chromium.launch_persistent_context(perfil, headless=True, no_viewport=True, args=["--remote-debugging-port=%d" % puerto])
            pg = ctx.pages[0] if ctx.pages else ctx.new_page()
            pg.set_viewport_size(VENTANA)  # solo la pestaña de medición; Lighthouse emula su propio escritorio
            v["chromium"] = ctx.browser.version
            datos["arranque_navegador_s"] = time.perf_counter() - t
            if v["chromium"] != VERSIONES["chromium"]:
                raise RuntimeError("Chromium %s, se exige %s" % (v["chromium"], VERSIONES["chromium"]))
            e.w("Versiones:", ", ".join("%s %s" % x for x in v.items()), "| sin interfaz (headless) | ventana %(width)dx%(height)d" % VENTANA)
            consola = []
            pg.on("console", lambda m: m.type == "error" and consola.append({"texto": m.text, "url": pg.url}))
            pg.on("pageerror", lambda ex: consola.append({"texto": str(ex), "url": pg.url}))
            actual = None
            for nombre, ruta, usuario, con_axe, texto in PANTALLAS:
                if usuario != actual:
                    t = time.perf_counter()
                    rol = iniciar_sesion(pg, usuario)
                    inicio[CUENTAS[usuario]] = time.perf_counter() - t
                    actual = usuario
                    e.w("\nSesión iniciada con %s (%s, rol %s) en %s" % (CUENTAS[usuario], usuario, rol, fmt(inicio[CUENTAS[usuario]])))
                url = WEB + ruta
                reg = {"pantalla": nombre, "ruta": ruta, "cuenta": CUENTAS[usuario], "tiempos": {}}
                datos["pantallas"].append(reg)
                tp = time.perf_counter()
                e.w("\n== %s (%s)" % (ruta, CUENTAS[usuario]))

                def bloque(clave, fn):
                    t = time.perf_counter()
                    try:
                        return fn()
                    except Exception as ex:
                        msg = "%s %s: %s" % (ruta, clave, " ".join(str(ex).split())[:500])
                        datos["errores"].append(msg)
                        e.w("  ERROR", msg)
                        return None
                    finally:
                        reg["tiempos"][clave] = time.perf_counter() - t

                def cargar():
                    pg.goto(url)
                    esperar_carga(pg)
                    cuerpo = pg.locator("body").inner_text()
                    final = pg.url[len(WEB):]
                    reg.update(url_final=final, redirige=final.rstrip("/") != ruta, texto_esperado=texto, texto_presente=texto.lower() in cuerpo.lower(),
                               encabezados=[x.strip() for x in pg.locator("h1,h2,h3,h4,h5,h6").all_inner_texts()][:4])
                    if reg["redirige"]:
                        datos["errores"].append("%s redirige a %s" % (ruta, final))
                    if not reg["texto_presente"]:
                        datos["errores"].append("%s: no aparece el texto esperado «%s»" % (ruta, texto))
                    e.w("  carga: URL final %s | encabezados %s | texto esperado «%s»: %s" % (final, reg["encabezados"], texto, reg["texto_presente"]))
                    return True

                cargada = bloque("carga", cargar)

                if cargada:
                    def medir():
                        m = pg.evaluate(MEDIR)
                        t_min = min(m["textos"], key=lambda x: x["px"])
                        e_min = min(m["textos"], key=lambda x: x["efectivo"])
                        chicos = [c for c in m["controles"] if c["ancho"] < UMBRAL_CONTROL - 0.005 or c["alto"] < UMBRAL_CONTROL - 0.005]
                        reg.update(lang=m["lang"], fuente_min=t_min["px"], fuente_min_ejemplo=t_min, fuente_efectiva_min=e_min["efectivo"], fuente_efectiva_ejemplo=e_min,
                                   textos=len(m["textos"]), textos_menores_12=sum(x["px"] < UMBRAL_FUENTE for x in m["textos"]),
                                   controles=len(m["controles"]), controles_menores_44=len(chicos),
                                   menores_por_clase={k: sum(c["clase"] == k for c in chicos) for k in ("boton", "enlace", "campo")},
                                   campos_menores_con_caja_de_44=sum(c.get("caja_ancho", 0) >= UMBRAL_CONTROL and c.get("caja_alto", 0) >= UMBRAL_CONTROL for c in chicos),
                                   detalle_menores_44=chicos, detalle_controles=m["controles"])
                        e.w("  lang=%r" % m["lang"])
                        e.w("  fuente menor: %s px (<%s> «%s») | textos bajo 12 px: %d de %d | menor tamaño con escalado CSS: %s px («%s»)" % (
                            px(t_min["px"]), t_min["tag"], t_min["texto"], reg["textos_menores_12"], len(m["textos"]), px(e_min["efectivo"]), e_min["texto"]))
                        e.w("  controles bajo 44x44 px: %d de %d %s" % (len(chicos), len(m["controles"]), reg["menores_por_clase"]))
                        for c in chicos:
                            caja = " | caja visual del campo %s x %s" % (px(c["caja_ancho"]), px(c["caja_alto"])) if "caja_alto" in c else ""
                            e.w("    %-6s %7s x %-7s <%s> %s%s" % (c["clase"], px(c["ancho"]), px(c["alto"]), c["tag"], c["nombre"] or "(sin nombre)", caja))

                    bloque("tamanos_lang", medir)

                    if con_axe:
                        def axe():
                            r = correr_axe(pg)
                            axe_out[ruta] = dict(r, cuenta=CUENTAS[usuario])
                            reg["axe"] = resumir_axe(r)
                            if r["testEngine"]["version"] != VERSIONES["axe-core"]:
                                raise RuntimeError("axe %s en la página" % r["testEngine"]["version"])
                            e.w("  axe: %d reglas con violaciones, %d aprobadas, %d por revisar" % (len(r["violations"]), len(r["passes"]), len(r["incomplete"])))
                            for x in r["violations"]:
                                e.w("    %s %s: %d nodo(s): %s" % (x["impact"], x["id"], len(x["nodes"]), x["help"]))
                            for c in reg["axe"]["contraste_fallas"]:
                                e.w("      contraste %s:1 (exige %s) %s sobre %s, %s | %s" % (c["razon"], c["exigida"], c["texto"], c["fondo"], c["fuente"], c["selector"][:90]))
                            e.w("    contraste sin determinar por axe: %d nodo(s)" % reg["axe"]["contraste_sin_determinar"])

                        bloque("axe", axe)
                    else:
                        e.w("  axe: no corresponde en esta pantalla (alcance definido)")

                    bloque("captura", lambda: pg.screenshot(path=ruta_ev("CP-27_%s.png" % nombre), full_page=True, animations="disabled"))

                def lighthouse():
                    lhr = correr_lighthouse(url, puerto, temporal, nombre)
                    res = resumir_lighthouse(lhr, url)
                    res["captura"] = extraer_captura(lhr, nombre)
                    reg["lighthouse"] = res
                    lh_out[ruta] = dict(lhr, cuenta=CUENTAS[usuario])
                    e.w("  Lighthouse: %s | URL final %s | emulación %sx%s" % (res["puntaje"], res["url_final"], res["emulacion"]["width"], res["emulacion"]["height"]))
                    for f in res["fallas"]:
                        e.w("    falla %s (peso %s): %d elemento(s)" % (f["id"], f["peso"], f["elementos"]))
                    for a in res["avisos"]:
                        e.w("    aviso:", a)
                    if not res["en_la_pantalla_pedida"]:
                        raise RuntimeError("Lighthouse terminó en %s en vez de %s: resultado no válido para la pantalla" % (res["url_final"], url))
                    if usuario and not pg.evaluate("()=>!!localStorage.getItem('token')"):
                        raise RuntimeError("la sesión se borró durante Lighthouse")

                bloque("lighthouse", lighthouse)
                reg["tiempos"]["total"] = time.perf_counter() - tp
                e.w("  tiempos:", ", ".join("%s %s" % (k, fmt(s)) for k, s in reg["tiempos"].items()))
            datos["errores_consola"] = consola
            ctx.close()
    finally:
        shutil.rmtree(perfil, ignore_errors=True)
        shutil.rmtree(temporal, ignore_errors=True)

    regs = datos["pantallas"]
    datos["verificaciones"] = {"axe": sum("axe" in r for r in regs),
                               "lighthouse": sum(r.get("lighthouse", {}).get("en_la_pantalla_pedida", False) for r in regs),
                               "fuente": sum("fuente_min" in r for r in regs), "controles_44": sum("controles" in r for r in regs),
                               "lang": sum("lang" in r for r in regs)}
    datos["verificaciones"]["total"] = sum(datos["verificaciones"].values())
    datos["inicio_sesion_s"] = inicio
    e.w("\nVerificaciones ejecutadas:", datos["verificaciones"])
    e.w("Errores de consola del navegador:", len(datos["errores_consola"]))
    for x in datos["errores_consola"]:
        e.w("  ", x["url"], x["texto"][:200])
    e.w("Errores de la corrida:", datos["errores"] or "ninguno")
    e.w(MANUAL)
    guardar("axe_cp27%s.json" % sufijo, axe_out)
    guardar("lighthouse_cp27%s.json" % sufijo, lh_out)
    guardar("CP-27%s.json" % sufijo, datos)

    # Fin del tiempo medido: todas las salidas de la corrida ya están escritas. Después solo se anota la cifra.
    total = time.perf_counter() - T0
    suma = lambda k: sum(r["tiempos"].get(k, 0) for r in regs)
    bloques = {"axe": suma("axe"), "lighthouse": suma("lighthouse"), "tamanos_y_lang": suma("tamanos_lang")}
    otros = {"arranque_navegador": datos["arranque_navegador_s"], "inicio_de_sesion": sum(inicio.values()),
             "carga_de_pantallas": suma("carga"), "capturas": suma("captura")}
    otros["resto (importaciones, versiones, escritura y cierre)"] = total - sum(bloques.values()) - sum(otros.values())
    datos.update(segundos=total, bloques=bloques, otros=otros)
    guardar("CP-27%s.json" % sufijo, datos)
    e.w("\nBloques:", " | ".join("%s %s" % (k, fmt(s)) for k, s in bloques.items()))
    e.w("Otros:", " | ".join("%s %s" % (k, fmt(s)) for k, s in otros.items()))
    e.w("TIEMPO TOTAL de la corrida: %s (%s s)" % (fmt(total), num(total)))
    return 1 if datos["errores"] else 0


def huella(r):
    """Resultados de una pantalla sin tiempos, para comparar corridas."""
    return json.dumps({"axe": r.get("axe", {}).get("por_impacto"), "lh": r.get("lighthouse", {}).get("puntaje"),
                       "fuente": r.get("fuente_min"), "chicos": r.get("controles_menores_44"), "lang": r.get("lang"),
                       "redirige": r.get("redirige")}, sort_keys=True)


def resumen():
    runs = [json.load(open(ruta_ev("CP-27_corrida%d.json" % n), encoding="utf8")) for n in (1, 2, 3)]
    if any("segundos" not in r for r in runs):
        raise SystemExit("Hay corridas sin terminar: no se calcula la mediana")
    e = Ev("CP-27")
    mediana = statistics.median(r["segundos"] for r in runs)
    ult = runs[-1]
    e.w("CP-27 parte A (automática), resumen de 3 corridas, %s" % time.strftime("%Y-%m-%d %H:%M"))
    e.w(MANUAL)
    e.step(1, "versiones y condiciones")
    e.w(", ".join("%s %s" % x for x in ult["versiones"].items()))
    e.w("Chromium sin interfaz (headless) | tamaños y axe en ventana 1280x900 | Lighthouse: preset desktop, solo accesibilidad, 1 corrida por pantalla")
    e.w("axe: reglas", ", ".join(AXE_TAGS), "| base.dump recargada antes de cada corrida (fuera del tiempo medido) | EX_A1 =", EX_A1)

    e.step(2, "tiempo por corrida y mediana")
    for r in runs:
        e.w("Corrida %s (inicio %s): %s (%s s) | %s | verificaciones %d | errores %d" % (
            r["corrida"], r["inicio"], fmt(r["segundos"]), num(r["segundos"]),
            " | ".join("%s %s" % (k, fmt(s)) for k, s in r["bloques"].items()), r["verificaciones"]["total"], len(r["errores"])))
        e.w("    otros:", " | ".join("%s %s" % (k, fmt(s)) for k, s in r["otros"].items()))
    e.w("MEDIANA (valor oficial): %s (%s s)" % (fmt(mediana), num(mediana)))
    e.w("Mediana por bloque (no necesariamente suma la mediana total):",
        " | ".join("%s %s" % (k, fmt(statistics.median(r["bloques"][k] for r in runs))) for k in ult["bloques"]))
    e.w("\nTiempo por pantalla (corridas 1 / 2 / 3, segundos):")
    for i, reg in enumerate(ult["pantallas"]):
        e.w("  " + reg["ruta"])
        for k in reg["tiempos"]:
            valores = [r["pantallas"][i]["tiempos"].get(k, 0) for r in runs]
            e.w("    %-13s %s | mediana %s" % (k, " / ".join(num(x, 2) for x in valores), num(statistics.median(valores), 2)))

    e.step(3, "resultados por pantalla (corrida 3; la comparación entre corridas va al final)")
    e.w("ruta | cuenta | Lighthouse | axe serious (reglas/nodos) | axe critical | fuente menor px | controles <44 px | lang | URL final")
    for r in ult["pantallas"]:
        def imp(k):
            if "axe" not in r:
                return "no se corre"
            g = r["axe"]["por_impacto"].get(k)
            return "%d/%d %s" % (len(g["reglas"]), g["nodos"], ",".join(x["id"] for x in g["reglas"])) if g else "0"
        e.w(" | ".join(str(x) for x in (r["ruta"], r["cuenta"], r.get("lighthouse", {}).get("puntaje", "NO MEDIDO"), imp("serious"), imp("critical"),
                                        px(r["fuente_min"]) if "fuente_min" in r else "NO MEDIDO",
                                        "%d de %d" % (r["controles_menores_44"], r["controles"]) if "controles" in r else "NO MEDIDO",
                                        r.get("lang"), r.get("url_final"))))
    otros_impactos = {}
    for r in ult["pantallas"]:
        for k, g in r.get("axe", {}).get("por_impacto", {}).items():
            if k not in ("serious", "critical"):
                otros_impactos.setdefault(r["ruta"], {})[k] = g
    e.w("Violaciones de axe de otros impactos:", otros_impactos or "ninguna")
    red = [(r["ruta"], r["url_final"]) for r in ult["pantallas"] if r.get("redirige")]
    e.w("Rutas que redirigen:", red or "ninguna")

    e.step(4, "criterios de aceptación de la parte A")
    P = ult["pantallas"]
    con_axe = [r for r in P if "axe" in r]
    criterios = []

    def criterio(nombre, malas, medidas, previstas, nota=""):
        estado = "FALLA" if malas else ("APROBADO" if medidas == previstas else "NO EVALUADO COMPLETO")
        criterios.append({"criterio": nombre, "estado": estado, "pantallas_medidas": medidas, "pantallas_previstas": previstas, "fallan": malas, "nota": nota})
        e.w("%s | %s (medidas %d de %d)" % (estado, nombre, medidas, previstas))
        for m in malas:
            e.w("    ", m)
        if nota:
            e.w("     Nota:", nota)

    n_axe = sum(x[3] for x in PANTALLAS)
    n_all = len(PANTALLAS)
    graves = []
    for r in con_axe:
        g = ["%s %s (%d nodos)" % (k, x["id"], x["nodos"]) for k in ("serious", "critical") for x in r["axe"]["por_impacto"].get(k, {}).get("reglas", [])]
        if g:
            graves.append("%s: %s" % (r["ruta"], "; ".join(g)))
    criterio("axe sin violaciones serious ni critical", graves, len(con_axe), n_axe)
    lh = [r for r in P if r.get("lighthouse", {}).get("en_la_pantalla_pedida")]
    criterio("Lighthouse Accesibilidad de 90 o más", ["%s: %s" % (r["ruta"], r["lighthouse"]["puntaje"]) for r in lh if r["lighthouse"]["puntaje"] < UMBRAL_LH], len(lh), n_all)
    cont = []
    for r in con_axe:
        c = r["axe"]["contraste_fallas"]
        if c:
            cont.append("%s: %d nodo(s), razón mínima %s:1" % (r["ruta"], len(c), px(min(x["razon"] for x in c))))
    for r in lh:
        if "axe" not in r and any(f["id"] == "color-contrast" for f in r["lighthouse"]["fallas"]):
            cont.append("%s: auditoría color-contrast de Lighthouse fallida (%d elemento(s))" % (r["ruta"], next(f["elementos"] for f in r["lighthouse"]["fallas"] if f["id"] == "color-contrast")))
    indet = {r["ruta"]: r["axe"]["contraste_sin_determinar"] for r in con_axe if r["axe"]["contraste_sin_determinar"]}
    criterio("Contraste de 4,5:1 (texto normal) y 3:1 (texto grande)", cont, len(con_axe) + sum("axe" not in r for r in lh), n_all,
             "axe en %d pantallas y la auditoría color-contrast de Lighthouse en la restante. Nodos que axe no pudo determinar (revisión manual): %s" % (len(con_axe), indet or "ninguno"))
    f = [r for r in P if "fuente_min" in r]
    criterio("Fuente de 12 px o más", ["%s: %s px (%d textos bajo 12 px)" % (r["ruta"], px(r["fuente_min"]), r["textos_menores_12"]) for r in f if r["fuente_min"] < UMBRAL_FUENTE], len(f), n_all,
             "tamaño CSS calculado (font-size). Con el escalado por transform baja aún más en: %s" % (
                 {r["ruta"]: r["fuente_efectiva_min"] for r in f if r["fuente_efectiva_min"] < r["fuente_min"]} or "ninguna pantalla"))
    c = [r for r in P if "controles" in r]
    criterio("Controles táctiles de 44x44 px o más", ["%s: %d de %d" % (r["ruta"], r["controles_menores_44"], r["controles"]) for r in c if r["controles_menores_44"]], len(c), n_all,
             "se mide la caja del propio elemento de cada botón, enlace y campo visible. Campos contados como menores cuya caja visual (MUI) mide 44x44 o más: %s" % (
                 {r["ruta"]: r["campos_menores_con_caja_de_44"] for r in c if r["campos_menores_con_caja_de_44"]} or "ninguno"))
    l = [r for r in P if "lang" in r]
    criterio("Atributo lang en español", ["%s: lang=%r" % (r["ruta"], r["lang"]) for r in l if not (r["lang"] or "").lower().startswith("es")], len(l), n_all)

    e.step(5, "comparación entre corridas")
    distintas = []
    for i, r in enumerate(ult["pantallas"]):
        h = [huella(x["pantallas"][i]) for x in runs]
        if len(set(h)) > 1:
            distintas.append(r["ruta"])
            e.w(r["ruta"], "difiere:", h)
    e.w("Pantallas con resultados distintos entre corridas:", distintas or "ninguna")
    for r in runs:
        for x in r["errores"]:
            e.w("Error en la corrida %s: %s" % (r["corrida"], x))
    e.w("\nArchivos: axe_cp27.json y lighthouse_cp27.json son los de la corrida 3; los de cada corrida quedan con sufijo _corrida<n>.")
    e.w("Capturas CP-27_<pantalla>.png y CP-27_lh_<pantalla>.webp: corrida 3.")

    shutil.copyfile(ruta_ev("axe_cp27_corrida3.json"), ruta_ev("axe_cp27.json"))
    shutil.copyfile(ruta_ev("lighthouse_cp27_corrida3.json"), ruta_ev("lighthouse_cp27.json"))
    guardar("CP-27_tiempos.json", {
        "mediana_s": mediana, "mediana": fmt(mediana), "criterios": criterios,
        "corridas": [{"corrida": r["corrida"], "inicio": r["inicio"], "segundos": r["segundos"], "duracion": fmt(r["segundos"]), "bloques_s": r["bloques"], "otros_s": r["otros"],
                      "pantallas_s": {p["ruta"]: p["tiempos"] for p in r["pantallas"]}, "verificaciones": r["verificaciones"], "errores": r["errores"]} for r in runs]})


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "preparar":
        codigo, err = restore()
        print("base.dump recargada" if codigo == 0 else "No se pudo restaurar base.dump: " + err)
        sys.exit(codigo)
    elif arg == "resumen":
        resumen()
    elif arg.isdigit():
        sys.exit(corrida(int(arg)))
    else:
        sys.exit(__doc__)
