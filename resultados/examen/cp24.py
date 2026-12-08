"""CP-24: disponibilidad del servicio y actualizacion con migracion de datos segura.

Uso (con el python que tiene uptime-kuma-api, requests y playwright):
  python cp24.py                              ejecucion completa (3 horas de observacion)
  python cp24.py --ensayo --salida CARPETA    ensayo de 8 minutos para validar el guion (no es evidencia)
  python cp24.py --informe [--salida CARPETA] recalcula y regenera el informe desde los datos guardados

AUTOMATICO: verificacion del ambiente, restauracion del estado base, Uptime Kuma (contenedor, cuenta y
monitores), sondeo independiente, linea base, actualizacion, comparacion, volver atras, caida de la API,
caida de la base de datos, bloqueo de suspension, exportacion, capturas, calculos e informe.
MANUAL: tener Docker abierto, instalar la libreria (pip install uptime-kuma-api), revisar las capturas
e informe y registrar el resultado en casos.json.

Salidas: resultados/cp24/ (datos, logs, capturas, respaldo, INFORME_CP24.md) y evidencia/CP-24.txt.
Una nueva ejecucion mueve los datos anteriores a resultados/cp24/anterior_<fecha>/ y borra el volumen
propio de Uptime Kuma (cp24_kuma_data) para partir sin historial.
"""
import argparse, csv, ctypes, datetime, json, os, platform, re, shutil, subprocess, sys, threading, time

sys.dont_write_bytecode = True
import requests
import qa

ROOT = qa.ROOT
PROJ = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "CodigoFuenteETB")
BASE_CP24 = os.path.join(ROOT, "cp24")
API, WEB = qa.API, qa.WEB
PG, BE, FE = "cuidarteplus-postgres-et", "cuidarteplus-backend-et", "cuidarteplus-frontend-et"
IMAGENES = {BE: "cuidarteplus-et-cuidarteplus-backend-et", FE: "cuidarteplus-et-cuidarteplus-frontend-et"}
VOLUMEN_PG = "cuidarteplus-et_postgres_data"
KUMA, KUMA_VOL, KUMA_IMG = "cp24-kuma", "cp24_kuma_data", "louislam/uptime-kuma:1"
KUMA_URL = "http://localhost:3001"
KUMA_USER, KUMA_PASS = "qa_kuma", "Cuidarte#Kuma2026"  # cuenta local de prueba, publicada solo en 127.0.0.1
MONITORES = {"API": "http://host.docker.internal:4445/", "WEB": "http://host.docker.internal:3334/"}
DUMP = "respaldo_cp24_previo.dump"
VENTANA_MAX_S, RECUPERACION_MAX_S, OBJETIVO = 30 * 60, 60, 99.5

OUT = LOGS = None
R = {}
E = None          # evidencia/CP-24.txt (formato comun de los casos)
_paso = None
_candado = threading.Lock()


# ---------------------------------------------------------------- utilidades
def iso(t=None):
    d = datetime.datetime.now() if t is None else datetime.datetime.fromtimestamp(t)
    return d.astimezone().isoformat(timespec="milliseconds")


def epoch(texto):
    return datetime.datetime.fromisoformat(texto).timestamp()


def log(msg, evidencia=False):
    linea = "%s | %s" % (iso(), msg)
    with _candado:
        print(linea, flush=True)
        for nombre in ["cp24"] + ([_paso] if _paso else []):
            with open(os.path.join(LOGS, nombre + ".log"), "a", encoding="utf8") as f:
                f.write(linea + "\n")
    if evidencia and E:
        E.f.write(linea + "\n")
        E.f.flush()


def paso(archivo, numero, titulo):
    global _paso
    _paso = archivo
    E.step(numero, titulo)
    log("EVENTO inicio: " + titulo)


def guardar():
    with open(os.path.join(OUT, "resultados_cp24.json"), "w", encoding="utf8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)


def sh(cmd, check=False, timeout=900, registrar=True, cwd=PROJ):
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8", errors="replace", timeout=timeout, cwd=cwd,
                       env=dict(os.environ, MSYS_NO_PATHCONV="1"))
    if registrar:
        log("$ %s -> codigo %s en %.2f s" % (" ".join(cmd), r.returncode, time.time() - t0))
        salida = (r.stdout + r.stderr).strip()
        if salida:
            log("  " + salida[-3000:].replace("\n", "\n  "))
    if check and r.returncode != 0:
        raise RuntimeError("fallo (%s): %s: %s" % (r.returncode, " ".join(cmd), (r.stdout + r.stderr)[-600:]))
    return r


def compose(*args, **kw):
    return sh(["docker-compose"] + list(args), **kw)


def psql(consulta, check=True):
    r = sh(["docker", "exec", PG, "psql", "-U", "postgres", "-d", "cuidarteplus", "-v", "ON_ERROR_STOP=1", "-tAc", consulta],
           check=check, registrar=False)
    return r.stdout.strip()


def inspeccionar(contenedor):
    formato = "{{.State.Running}}|{{.State.Pid}}|{{.State.StartedAt}}|{{.State.FinishedAt}}|{{.RestartCount}}|{{.State.ExitCode}}|{{.HostConfig.RestartPolicy.Name}}|{{.Image}}"
    r = sh(["docker", "inspect", contenedor, "--format", formato], check=True, registrar=False)
    c = ["running", "pid", "started_at", "finished_at", "restart_count", "exit_code", "restart_policy", "image"]
    d = dict(zip(c, r.stdout.strip().split("|")))
    d["running"] = d["running"] == "true"
    d["pid"], d["restart_count"], d["exit_code"] = int(d["pid"]), int(d["restart_count"]), int(d["exit_code"])
    return d


def http_ok(url):
    def f():
        try:
            c = requests.get(url, timeout=3).status_code
            return c == 200, "HTTP %s" % c
        except requests.RequestException as ex:
            return False, type(ex).__name__
    return f


def api_datos():
    try:
        r = requests.get(API + "/tipo-examen", timeout=3)
        n = len(r.json()) if r.status_code == 200 else 0
        return r.status_code == 200 and n > 0, "HTTP %s filas=%s" % (r.status_code, n)
    except (requests.RequestException, ValueError) as ex:
        return False, type(ex).__name__


def bd_lista():
    r = subprocess.run(["docker", "exec", PG, "psql", "-h", "127.0.0.1", "-U", "postgres", "-d", "cuidarteplus", "-tAc", "select 1"],
                       capture_output=True, text=True, timeout=20)
    return r.returncode == 0 and r.stdout.strip() == "1", "codigo %s" % r.returncode


class Muestreo:
    """Consulta varias comprobaciones en paralelo cada `cada` segundos y guarda todas las muestras."""

    def __init__(self, comprobaciones, cada=0.25):
        self.c, self.cada = comprobaciones, cada
        self.muestras = {k: [] for k in comprobaciones}
        self.fin = threading.Event()
        self.hilos = [threading.Thread(target=self._ciclo, args=(k,), daemon=True) for k in comprobaciones]
        for h in self.hilos:
            h.start()

    def _ciclo(self, k):
        while not self.fin.is_set():
            t = time.time()
            try:
                ok, detalle = self.c[k]()
            except Exception as ex:
                ok, detalle = False, type(ex).__name__
            self.muestras[k].append((t, time.time(), ok, detalle))
            self.fin.wait(max(0.0, self.cada - (time.time() - t)))

    def parar(self):
        self.fin.set()
        for h in self.hilos:
            h.join(timeout=30)

    def primera_ok(self, k, desde):
        return next((m[1] for m in list(self.muestras[k]) if m[0] >= desde and m[2]), None)

    def estado(self, k, desde):
        """(primer fallo posterior a `desde`, inicio del ultimo tramo correcto, duracion de ese tramo)."""
        m = [x for x in list(self.muestras[k]) if x[1] >= desde]
        falla = next((x for x in m if not x[2]), None)
        if falla is None:
            return None, None, 0
        ultimo_fallo = max(i for i, x in enumerate(m) if not x[2])
        cola = m[ultimo_fallo + 1:]
        if not cola:
            return falla[0], None, 0
        return falla[0], cola[0][1], cola[-1][1] - cola[0][1]

    def volcar(self, archivo):
        with open(os.path.join(OUT, archivo), "w", newline="", encoding="utf8") as f:
            w = csv.writer(f)
            w.writerow(["comprobacion", "enviada", "respondida", "correcta", "detalle"])
            for k, filas in self.muestras.items():
                for a, b, ok, d in filas:
                    w.writerow([k, iso(a), iso(b), int(ok), d])


def esperar_ok(muestreo, claves, desde, maximo):
    fin = time.time() + maximo
    while time.time() < fin:
        t = {k: muestreo.primera_ok(k, desde) for k in claves}
        if all(t.values()):
            return t
        time.sleep(0.2)
    return {k: muestreo.primera_ok(k, desde) for k in claves}


# ---------------------------------------------------------------- suspension
class SinSuspension:
    def __init__(self):
        s = platform.system()
        self.proc = None
        if s == "Windows":
            previo = ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
            if previo == 0:
                raise RuntimeError("No se pudo bloquear la suspension (SetThreadExecutionState)")
            self.metodo = "Windows: SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED) durante la prueba"
        elif s == "Darwin":
            self.proc = subprocess.Popen(["caffeinate", "-i", "-s", "-w", str(os.getpid())])
            self.metodo = "macOS: caffeinate -i -s"
        else:
            self.proc = subprocess.Popen(["systemd-inhibit", "--what=sleep:idle", "--why=CP-24", "sleep", "infinity"])
            self.metodo = "Linux: systemd-inhibit --what=sleep:idle"

    def liberar(self):
        if platform.system() == "Windows":
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
        elif self.proc:
            self.proc.terminate()


def eventos_de_energia(desde, hasta):
    if platform.system() != "Windows":
        return None
    script = ("$e = Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=[datetime]'%s'; EndTime=[datetime]'%s'} -ErrorAction SilentlyContinue | "
              "Where-Object { ($_.ProviderName -match 'Kernel-Power' -and $_.Id -in 41,42,107,506,507) -or ($_.ProviderName -match 'Power-Troubleshooter') "
              "-or ($_.ProviderName -eq 'EventLog' -and $_.Id -in 6005,6006,6008) }; "
              "$e | ForEach-Object { '{0:o} {1} {2}' -f $_.TimeCreated, $_.ProviderName, $_.Id }") % (desde[:19], hasta[:19])
    r = sh(["powershell", "-NoProfile", "-Command", script], registrar=False, timeout=120)
    return [l for l in r.stdout.strip().splitlines() if l.strip()]


# ---------------------------------------------------------------- estado de la aplicacion
def tablas_y_columnas():
    filas = psql("select table_name, column_name from information_schema.columns where table_schema='public' order by table_name, ordinal_position")
    d = {}
    for l in filas.splitlines():
        t, c = l.split("|")
        d.setdefault(t, []).append(c)
    return d


def login_descarga():
    doc = qa.IDS["DOC_A1"]
    res = {"hora": iso(), "login_http": None, "descarga_http": None, "sha256": None, "bytes": None}
    try:
        r = requests.post(API + "/autenticacion/login", json={"nombre_usuario": "qa_medico1", "password": qa.PW["qa_medico1"]}, timeout=30)
        res["login_http"] = r.status_code
        if r.status_code == 200:
            d = requests.get(API + "/documentos/%s" % doc, headers={"Authorization": "Bearer " + r.json()["token"]}, timeout=60)
            res.update(descarga_http=d.status_code, bytes=len(d.content), sha256=qa.sha_b(d.content))
    except requests.RequestException as ex:
        res["error"] = type(ex).__name__
    return res


def foto(clave, titulo, login_primero=False):
    """Filas por tabla, huella md5 de las columnas de la linea base, SHA-256 de DOC_A1, login y descarga.
    En la linea base el login se hace antes de contar; en los demas puntos se cuenta antes, porque cada
    login agrega una fila en auditoria."""
    f = {"titulo": titulo, "hora": iso()}
    if login_primero:
        f["acceso"] = login_descarga()
    cols = tablas_y_columnas()
    referencia = R["fotos"]["linea_base"]["columnas"] if "linea_base" in R["fotos"] else cols
    f["columnas"] = cols
    f["filas"] = {t: int(psql("select count(*) from %s" % t)) for t in sorted(cols)}
    f["huella"] = {}
    for t in sorted(referencia):
        faltan = [c for c in referencia[t] if c not in cols.get(t, [])]
        if faltan:
            f["huella"][t] = "faltan columnas: " + ",".join(faltan)
            continue
        f["huella"][t] = psql("select md5(coalesce(string_agg(x::text, chr(10) order by x::text), '')) from (select %s from %s) x"
                              % (", ".join(referencia[t]), t))
    f["sha256_bd"] = psql("select encode(sha256(documento),'hex') from documentos_examen where id=%s" % qa.IDS["DOC_A1"])
    f["columna_eliminado_en"] = "eliminado_en" in cols.get("examen_medico", [])
    if f["columna_eliminado_en"]:
        f["eliminado_en_no_nulos"] = int(psql("select count(eliminado_en) from examen_medico"))
    f["hora_conteo"] = iso()
    if not login_primero:
        f["acceso"] = login_descarga()
    R["fotos"][clave] = f
    log("%s: filas %s" % (titulo, f["filas"]), True)
    log("%s: SHA-256 DOC_A1 en BD %s" % (titulo, f["sha256_bd"]), True)
    log("%s: login HTTP %s, descarga HTTP %s, SHA-256 descargado %s" % (titulo, f["acceso"]["login_http"], f["acceso"]["descarga_http"], f["acceso"]["sha256"]), True)
    log("%s: columna eliminado_en presente: %s" % (titulo, f["columna_eliminado_en"]), True)
    guardar()
    return f


def comparar(clave, contra="linea_base"):
    a, b = R["fotos"][contra], R["fotos"][clave]
    d = {"filas_distintas": {t: [a["filas"].get(t), b["filas"].get(t)] for t in set(a["filas"]) | set(b["filas"]) if a["filas"].get(t) != b["filas"].get(t)},
         "huellas_distintas": sorted(t for t in set(a["huella"]) | set(b["huella"]) if a["huella"].get(t) != b["huella"].get(t)),
         "sha_bd_igual": a["sha256_bd"] == b["sha256_bd"],
         "sha_descarga_igual": bool(b["acceso"]["sha256"]) and a["acceso"]["sha256"] == b["acceso"]["sha256"]}
    log("Comparacion %s contra %s: %s" % (clave, contra, d), True)
    return d


# ---------------------------------------------------------------- precondiciones
def demo_docker_kill():
    """Comprueba en un contenedor desechable por que no sirve docker kill para simular una caida."""
    n = "cp24-demo"
    sh(["docker", "rm", "-f", n])
    sh(["docker", "run", "-d", "--name", n, "--restart", "unless-stopped", "postgres:15-alpine", "sleep", "900"], check=True)
    time.sleep(12)  # la politica de reinicio solo se activa tras 10 s en ejecucion
    sh(["docker", "kill", n], check=True)
    time.sleep(10)
    a = inspeccionar(n)
    sh(["docker", "start", n], check=True)
    time.sleep(12)
    antes = inspeccionar(n)
    sh(["docker", "run", "--rm", "--pid=host", "--entrypoint", "kill", "postgres:15-alpine", "-9", str(antes["pid"])], check=True)
    time.sleep(10)
    b = inspeccionar(n)
    sh(["docker", "rm", "-f", n])
    R["demo_kill"] = {"docker_kill": {"corriendo_10s_despues": a["running"], "reinicios": a["restart_count"]},
                      "kill_proceso": {"corriendo_10s_despues": b["running"], "reinicios": b["restart_count"] - antes["restart_count"]}}
    log("Demostracion de metodo: %s" % R["demo_kill"], True)
    if not (b["running"] and b["restart_count"] > antes["restart_count"]):
        raise RuntimeError("El metodo de caida (kill -9 al proceso principal) no activo el reinicio en la demostracion")


def versiones():
    def uno(cmd):
        r = sh(cmd, registrar=False, timeout=120)
        return (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr).strip() else "no medido"
    so = "%s %s (%s)" % (platform.system(), platform.release(), platform.version())
    if platform.system() == "Windows":
        so = uno(["powershell", "-NoProfile", "-Command", "$o=Get-CimInstance Win32_OperatingSystem; $o.Caption + ' ' + $o.Version"])
    return {"Sistema operativo": so,
            "Docker Engine": uno(["docker", "version", "--format", "{{.Server.Version}} ({{.Server.Platform.Name}})"]),
            "Docker Compose": uno(["docker-compose", "version", "--short"]),
            "Uptime Kuma": uno(["docker", "run", "--rm", "--entrypoint", "node", KUMA_IMG, "-p", "require('/app/package.json').version"]),
            "Imagen de Uptime Kuma": uno(["docker", "image", "inspect", KUMA_IMG, "--format", "{{index .RepoDigests 0}}"]),
            "PostgreSQL": uno(["docker", "exec", PG, "psql", "-U", "postgres", "-V"]),
            "Python": platform.python_version(),
            "uptime-kuma-api": __import__("importlib.metadata", fromlist=["version"]).version("uptime-kuma-api")}


def desfase_reloj():
    a = time.time()
    r = sh(["docker", "exec", KUMA, "date", "+%s.%N"], registrar=False)
    b = time.time()
    return {"hora": iso(), "segundos_contenedor_menos_equipo": round(float(r.stdout.strip()) - (a + b) / 2, 3), "incertidumbre_s": round((b - a) / 2, 3)}


def api_kuma():
    from uptime_kuma_api import UptimeKumaApi
    api = UptimeKumaApi(KUMA_URL, timeout=30)
    if api.need_setup():
        api.setup(KUMA_USER, KUMA_PASS)
    api.login(KUMA_USER, KUMA_PASS)
    return api


def preparar():
    paso("00_preparacion", 0, "precondiciones")
    texto = open(os.path.join(PROJ, "docker-compose.yml"), encoding="utf8").read()
    R["compose_unless_stopped"] = len(re.findall(r"^\s+restart:\s*unless-stopped\s*$", texto, re.M))
    for c in (BE, FE, PG):
        pol = inspeccionar(c)["restart_policy"]
        R.setdefault("restart_policy", {})[c] = pol
        if pol != "unless-stopped":
            raise RuntimeError("%s no tiene restart unless-stopped (%s)" % (c, pol))
    log("docker-compose.yml: %d servicios con restart: unless-stopped; politica efectiva %s" % (R["compose_unless_stopped"], R["restart_policy"]), True)
    esperar_ambiente()
    codigo, err = qa.restore()
    if codigo != 0:
        raise RuntimeError("No se pudo restaurar base.dump: " + err)
    log("Estado base restaurado desde base.dump (sha256 %s)" % qa.sha(os.path.join(ROOT, "base.dump")), True)
    esperar_ambiente()
    acceso = login_descarga()
    original = qa.sha(os.path.join(qa.DAT, "resultado_examen.pdf"))
    log("Verificacion previa: login HTTP %s, descarga DOC_A1 HTTP %s, SHA-256 %s, igual al archivo original: %s"
        % (acceso["login_http"], acceso["descarga_http"], acceso["sha256"], acceso["sha256"] == original), True)
    if not (acceso["login_http"] == 200 and acceso["descarga_http"] == 200 and acceso["sha256"] == original):
        raise RuntimeError("Fallo el login o la descarga de DOC_A1 sobre el estado base")
    R["verificacion_previa"] = acceso
    for c, img in IMAGENES.items():
        sh(["docker", "tag", img + ":latest", img + ":cp24-previa"], check=True)
    demo_docker_kill()
    sh(["docker", "rm", "-f", KUMA])
    sh(["docker", "volume", "rm", KUMA_VOL])
    sh(["docker", "run", "-d", "--name", KUMA, "--restart", "unless-stopped", "--network", "cuidarteplus-network",
        "-p", "127.0.0.1:3001:3001", "-v", KUMA_VOL + ":/app/data", KUMA_IMG], check=True)
    fin = time.time() + 180
    while True:
        try:
            if requests.get(KUMA_URL, timeout=5).status_code == 200:
                break
        except requests.RequestException:
            pass
        if time.time() > fin:
            raise RuntimeError("Uptime Kuma no respondio en 180 s")
        time.sleep(2)
    time.sleep(5)
    api = api_kuma()
    api.disconnect()
    log("Uptime Kuma operativo en %s, cuenta de prueba creada" % KUMA_URL, True)
    R["versiones"] = versiones()
    R["desfase_reloj"] = [desfase_reloj()]
    log("Versiones: %s" % R["versiones"], True)
    guardar()


def esperar_ambiente(maximo=180):
    fin = time.time() + maximo
    while time.time() < fin:
        if http_ok(API + "/")()[0] and http_ok(WEB + "/")()[0] and bd_lista()[0] and api_datos()[0]:
            return
        time.sleep(2)
    raise RuntimeError("El ambiente no quedo listo en %d s" % maximo)


# ---------------------------------------------------------------- pasos
def ids_imagenes():
    return {c: sh(["docker", "image", "inspect", i + ":latest", "--format", "{{.Id}}"], check=True, registrar=False).stdout.strip() for c, i in IMAGENES.items()}


def volumen_creado():
    return sh(["docker", "volume", "inspect", VOLUMEN_PG, "--format", "{{.CreatedAt}}"], check=True, registrar=False).stdout.strip()


def actualizar():
    paso("01_actualizacion", 2, "actualizacion con migracion (conserva el volumen de PostgreSQL)")
    u = R["actualizacion"] = {"inicio_ventana": iso(), "completada": False, "imagenes_antes": ids_imagenes(), "volumen_antes": volumen_creado()}
    log("AVISO: inicio de la ventana de actualizacion", True)
    sh(["docker", "exec", PG, "pg_dump", "-U", "postgres", "-Fc", "cuidarteplus", "-f", "/tmp/" + DUMP], check=True)
    destino = os.path.join(OUT, DUMP)
    sh(["docker", "cp", "%s:/tmp/%s" % (PG, DUMP), destino], check=True)
    lista = sh(["docker", "exec", PG, "pg_restore", "--list", "/tmp/" + DUMP], check=True, registrar=False).stdout
    u["respaldo"] = {"hora": iso(), "ruta": os.path.relpath(destino, PROJ).replace("\\", "/"), "bytes": os.path.getsize(destino),
                     "sha256": qa.sha(destino), "tablas_con_datos": len(re.findall(r" TABLE DATA ", lista))}
    log("Respaldo previo: %s" % u["respaldo"], True)
    muestreo = None
    try:
        t0 = time.time()
        u["inicio_sin_servicio"] = iso(t0)
        muestreo = Muestreo({"API": http_ok(API + "/"), "WEB": http_ok(WEB + "/")})
        compose("stop", FE, BE, check=True)
        u["servicio_detenido"] = iso()
        t = time.time()
        # --no-cache: la duracion no depende de lo que haya quedado en la cache de ejecuciones anteriores
        b = compose("build", "--no-cache", BE, FE, check=False, timeout=1500)
        u["construccion_s"] = round(time.time() - t, 2)
        open(os.path.join(LOGS, "01_construccion.log"), "w", encoding="utf8").write(b.stdout + b.stderr)
        u["construccion_pasos_en_cache"] = len(re.findall(r"^#\d+ CACHED", b.stdout + b.stderr, re.M))
        if b.returncode != 0:
            raise RuntimeError("docker-compose build fallo (ver logs/01_construccion.log): " + (b.stdout + b.stderr)[-800:])
        sh(["docker", "cp", os.path.join(BASE_CP24, "migracion.sql"), PG + ":/tmp/migracion.sql"], check=True)
        sh(["docker", "exec", PG, "psql", "-U", "postgres", "-d", "cuidarteplus", "-v", "ON_ERROR_STOP=1", "--single-transaction", "-f", "/tmp/migracion.sql"], check=True)
        u["migracion_aplicada"] = iso()
        antes_de_subir = time.time()
        compose("up", "-d", "--no-deps", BE, FE, check=True)
        ok = esperar_ok(muestreo, ["API", "WEB"], antes_de_subir, 300)
        if not all(ok.values()):
            raise RuntimeError("API o WEB no respondieron 200 tras actualizar: %s" % ok)
        u["servicio_de_vuelta"] = {k: iso(v) for k, v in ok.items()}
        u["sin_servicio_s"] = {k: round(v - t0, 2) for k, v in ok.items()}
        u["sin_servicio_total_s"] = round(max(ok.values()) - t0, 2)
        u["fin_ventana"] = iso(max(ok.values()))
        u["completada"] = True
    finally:
        if muestreo:
            muestreo.parar()
            muestreo.volcar("muestras_actualizacion.csv")
        if not u["completada"]:
            log("ERROR en la actualizacion: se levanta la version anterior", True)
            for c, i in IMAGENES.items():
                sh(["docker", "tag", i + ":cp24-previa", i + ":latest"])
            compose("up", "-d", "--no-deps", "--no-build", BE, FE)
            u["fin_ventana"] = iso()
        u["imagenes_despues"], u["volumen_despues"] = ids_imagenes(), volumen_creado()
        guardar()
    log("Actualizacion: sin servicio %s s (por servicio %s), construccion %s s, volumen conservado: %s"
        % (u["sin_servicio_total_s"], u["sin_servicio_s"], u["construccion_s"], u["volumen_antes"] == u["volumen_despues"]), True)
    esperar_ambiente()
    foto("despues_actualizar", "Despues de actualizar")
    u["comparacion"] = comparar("despues_actualizar")
    guardar()


def volver_atras():
    paso("02_volver_atras", 4, "volver atras: pg_restore del respaldo y version anterior")
    v = R["volver_atras"] = {"inicio_ventana": iso(), "completado": False,
                             "auditoria_antes_de_restaurar": int(psql("select count(*) from auditoria"))}
    muestreo = None
    try:
        t0 = time.time()
        v["inicio_sin_servicio"] = iso(t0)
        muestreo = Muestreo({"API": http_ok(API + "/"), "WEB": http_ok(WEB + "/")})
        compose("stop", FE, BE, check=True)
        sh(["docker", "cp", os.path.join(OUT, DUMP), "%s:/tmp/%s" % (PG, DUMP)], check=True)
        t = time.time()
        sh(["docker", "exec", PG, "pg_restore", "-U", "postgres", "-d", "cuidarteplus", "--clean", "--if-exists", "--single-transaction", "--exit-on-error", "/tmp/" + DUMP], check=True)
        v["pg_restore_s"] = round(time.time() - t, 2)
        for c, i in IMAGENES.items():
            sh(["docker", "tag", i + ":cp24-previa", i + ":latest"], check=True)
        antes_de_subir = time.time()
        compose("up", "-d", "--no-deps", "--no-build", "--force-recreate", BE, FE, check=True)
        ok = esperar_ok(muestreo, ["API", "WEB"], antes_de_subir, 300)
        if not all(ok.values()):
            raise RuntimeError("API o WEB no respondieron 200 al volver atras: %s" % ok)
        v["servicio_de_vuelta"] = {k: iso(x) for k, x in ok.items()}
        v["sin_servicio_s"] = {k: round(x - t0, 2) for k, x in ok.items()}
        v["duracion_s"] = round(max(ok.values()) - t0, 2)
        v["fin_ventana"] = iso(max(ok.values()))
        v["completado"] = True
    finally:
        if muestreo:
            muestreo.parar()
            muestreo.volcar("muestras_volver_atras.csv")
        if not v["completado"]:
            log("ERROR al volver atras: se intenta levantar la aplicacion", True)
            compose("up", "-d", "--no-deps", "--no-build", BE, FE)
            v["fin_ventana"] = iso()
        v["imagenes_despues"] = ids_imagenes()
        guardar()
    log("Volver atras: %s s en total, pg_restore %s s" % (v["duracion_s"], v["pg_restore_s"]), True)
    esperar_ambiente()
    foto("despues_volver_atras", "Despues de volver atras")
    v["comparacion"] = comparar("despues_volver_atras")
    guardar()


def caida(clave, contenedor, titulo, archivo, numero, objetivos):
    """kill -9 al proceso principal desde fuera del contenedor y medicion de la recuperacion sin intervencion."""
    paso(archivo, numero, titulo)
    c = R[clave] = {"contenedor": contenedor}
    todas = {"API /": http_ok(API + "/"), "API datos (GET /tipo-examen)": api_datos, "WEB": http_ok(WEB + "/"), "BD (select 1)": bd_lista}
    m = Muestreo(todas)
    try:
        time.sleep(4)  # la API queda con una conexion reciente a la base, como en uso normal
        previo = {x: inspeccionar(x) for x in (BE, PG, FE)}
        c["antes"] = previo
        cmd = ["docker", "run", "--rm", "--pid=host", "--entrypoint", "kill", "postgres:15-alpine", "-9", str(previo[contenedor]["pid"])]
        c["comando"] = " ".join(cmd)
        t0 = time.time()
        c["hora"] = iso(t0)
        sh(cmd, check=True)
        c["comando_termino"] = iso()
        manual = False
        while True:
            time.sleep(0.5)
            estados = {k: m.estado(k, t0) for k in todas}
            fallidos = [k for k in todas if estados[k][0] is not None]
            estables = all(estados[k][1] is not None and estados[k][2] >= 15 for k in fallidos)
            reiniciado = inspeccionar(contenedor)["restart_count"] > previo[contenedor]["restart_count"]
            if time.time() - t0 > 20 and estables and (reiniciado or fallidos):
                break
            if time.time() - t0 > 120:
                break
        sin_volver = [k for k in objetivos if m.estado(k, t0)[0] is not None and m.estado(k, t0)[1] is None]
        despues = inspeccionar(contenedor)
        if sin_volver or not despues["running"]:
            manual = True
            log("ERROR sin recuperacion automatica a los 120 s (%s); se inicia a mano con docker start" % sin_volver, True)
            tm = time.time()
            sh(["docker", "start", contenedor, BE])
            c["manual"] = {"hora": iso(tm), "comando": "docker start %s %s" % (contenedor, BE)}
            ok = esperar_ok(m, objetivos, tm, 180)
            c["manual"]["segundos"] = {k: (round(v - tm, 2) if v else None) for k, v in ok.items()}
            time.sleep(10)
        c["automatica"] = not manual
        c["servicios"] = {}
        for k in todas:
            falla, vuelve, _ = m.estado(k, t0)
            c["servicios"][k] = {"fallo_observado": falla is not None, "primer_fallo": iso(falla) if falla else None,
                                 "vuelve": iso(vuelve) if vuelve else None,
                                 "segundos_desde_comando": round(vuelve - t0, 2) if vuelve else None,
                                 "detalles_de_fallo": sorted({x[3] for x in m.muestras[k] if x[0] >= t0 and not x[2]})}
        c["despues"] = {x: inspeccionar(x) for x in (BE, PG, FE)}
        c["reinicios"] = {x: c["despues"][x]["restart_count"] - previo[x]["restart_count"] for x in (BE, PG, FE)}
        fin = [epoch(s["vuelve"]) for s in c["servicios"].values() if s["vuelve"]]
        c["fin"] = iso(max(fin + [t0 + (0 if fin else 20)]))
    finally:
        m.parar()
        m.volcar("muestras_%s.csv" % clave)
        guardar()
    ev = sh(["docker", "events", "--since", str(int(t0) - 5), "--until", str(int(time.time()) + 1), "--filter", "container=" + BE,
             "--filter", "container=" + PG, "--filter", "event=die", "--filter", "event=start", "--filter", "event=kill", "--filter", "event=stop",
             "--format", "{{.TimeNano}} {{.Action}} {{.Actor.Attributes.name}} exit={{.Actor.Attributes.exitCode}}"])
    c["eventos_docker"] = []
    for l in ev.stdout.strip().splitlines():
        partes = l.split(None, 3)
        c["eventos_docker"].append({"hora": iso(int(partes[0]) / 1e9), "accion": partes[1], "contenedor": partes[2], "detalle": partes[3]})
    for x, nombre in ((BE, "api"), (PG, "bd")):
        r = sh(["docker", "logs", "--timestamps", "--since", str(int(t0) - 5), x], registrar=False)
        open(os.path.join(LOGS, "%s_contenedor_%s.log" % (archivo, nombre)), "w", encoding="utf8").write(r.stdout + r.stderr)
    for k, s in c["servicios"].items():
        log("%s | %s: fallo observado %s, responde de nuevo %s s despues del comando" % (titulo, k, s["fallo_observado"], s["segundos_desde_comando"]), True)
    log("%s: automatica %s, reinicios %s" % (titulo, c["automatica"], c["reinicios"]), True)
    guardar()
    esperar_ambiente()
    foto("despues_" + clave, "Despues de la " + titulo)
    guardar()


# ---------------------------------------------------------------- monitoreo, exportacion y capturas
def latidos_kuma():
    consulta = ("select h.id, h.monitor_id, m.name, h.time, h.status, h.ping, h.important, h.duration, replace(h.msg, char(10), ' ') as msg "
                "from heartbeat h join monitor m on m.id=h.monitor_id order by h.time, h.id")
    r = sh(["docker", "exec", KUMA, "sqlite3", "-header", "-csv", "/app/data/kuma.db", consulta], check=True, registrar=False)
    return r.stdout.replace("\r\n", "\n")


def avance(t0, duracion):
    partes = ["AVANCE %.0f de %.0f min" % ((time.time() - t0) / 60, duracion / 60)]
    try:
        filas = list(csv.DictReader(open(os.path.join(OUT, "sondeo.csv"), encoding="utf8")))
        for s in MONITORES:
            f = [x for x in filas if x["servicio"] == s]
            partes.append("sondeo %s %d chequeos, %d fallidos" % (s, len(f), sum(x["codigo_http"] != "200" for x in f)))
        k = list(csv.DictReader(latidos_kuma().splitlines()))
        for s in MONITORES:
            f = [x for x in k if x["name"].startswith(s)]
            partes.append("Kuma %s %d chequeos, %d fallidos" % (s, len(f), sum(x["status"] != "1" for x in f)))
    except Exception as ex:
        partes.append("no se pudo leer el estado: %s" % ex)
    log(" | ".join(partes))


def exportar():
    paso("05_exportacion", 6, "detener el monitoreo y exportar")
    api = api_kuma()
    try:
        for mid in R["monitores"].values():
            api.pause_monitor(mid)
        R["monitoreo_detenido"] = iso()
        time.sleep(3)
        resumen = {"exportado": iso(), "monitores": {}}
        disponibilidad, ping = api.uptime(), api.avg_ping()
        for s, mid in R["monitores"].items():
            m = api.get_monitor(mid)
            resumen["monitores"][s] = {"id": mid, "nombre": m["name"], "url": m["url"], "intervalo_s": m["interval"], "reintentos": m["maxretries"],
                                       "disponibilidad_segun_kuma": {str(k): v for k, v in disponibilidad.get(mid, {}).items()},
                                       "latencia_media_ms": ping.get(mid)}
    finally:
        api.disconnect()
    crudo = latidos_kuma()
    open(os.path.join(OUT, "kuma_heartbeat.csv"), "w", encoding="utf8", newline="\n").write(crudo)
    filas = list(csv.DictReader(crudo.splitlines()))
    resumen["eventos_importantes"] = [x for x in filas if x["important"] == "1"]
    with open(os.path.join(OUT, "kuma_exportacion.json"), "w", encoding="utf8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=1)
    log("Exportacion de Uptime Kuma: %d latidos" % len(filas), True)
    for s, d in resumen["monitores"].items():
        log("Uptime Kuma %s: disponibilidad segun Kuma %s" % (s, d["disponibilidad_segun_kuma"]), True)
    capturas()
    guardar()


def capturas():
    try:
        from playwright.sync_api import sync_playwright
        hechas = []
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1600, "height": 1100}, locale="es-ES")
            pg.goto(KUMA_URL + "/dashboard")
            pg.wait_for_selector("input[type=password]", timeout=30000)
            pg.locator("input[autocomplete=username], input[type=text]").first.fill(KUMA_USER)
            pg.locator("input[type=password]").first.fill(KUMA_PASS)
            pg.locator("button[type=submit]").click()
            pg.wait_for_timeout(5000)
            pg.screenshot(path=os.path.join(OUT, "kuma_panel_eventos.png"), full_page=True)
            hechas.append("kuma_panel_eventos.png")
            for s, mid in R["monitores"].items():
                pg.goto(KUMA_URL + "/dashboard/%s" % mid)
                pg.wait_for_timeout(5000)
                nombre = "kuma_monitor_%s.png" % s.lower()
                pg.screenshot(path=os.path.join(OUT, nombre), full_page=True)
                hechas.append(nombre)
            b.close()
        R["capturas"] = hechas
        log("Capturas de Uptime Kuma: %s" % ", ".join(hechas), True)
    except Exception as ex:
        R["capturas_error"] = str(ex)[:500]
        log("ERROR en las capturas de Uptime Kuma: %s" % ex, True)


# ---------------------------------------------------------------- ejecucion
def ejecutar(ensayo):
    global E
    if ensayo:
        intervalo, duracion = 20, 480
        agenda = {"actualizar": 45, "volver": 180, "api": 270, "bd": 360}
        cada_avance = 120
    else:
        intervalo, duracion = 60, 3 * 3600
        agenda = {"actualizar": 15 * 60, "volver": 45 * 60, "api": 60 * 60, "bd": 120 * 60}
        cada_avance = 15 * 60
    R.update({"ensayo": ensayo, "inicio_script": iso(), "intervalo_s": intervalo, "duracion_prevista_s": duracion,
              "agenda_s": agenda, "fotos": {}, "errores": []})
    E = qa.Ev("CP-24")
    E.w("CP-24", time.strftime("%Y-%m-%d %H:%M"), "(ENSAYO, no es evidencia)" if ensayo else "")
    desvelo = SinSuspension()
    R["sin_suspension"] = desvelo.metodo
    log(desvelo.metodo, True)
    sondeo = None
    try:
        preparar()
        paso("00_linea_base", 1, "linea base y activacion del monitoreo")
        t0 = time.time() + 5
        R["inicio_prueba"] = iso(t0)
        sondeo = subprocess.Popen([sys.executable, os.path.join(BASE_CP24, "sondeo.py"), "--salida", os.path.join(OUT, "sondeo.csv"),
                                   "--inicio", str(t0), "--intervalo", str(intervalo), "--duracion", str(duracion)],
                                  stdout=open(os.path.join(LOGS, "sondeo_salida.log"), "w"), stderr=subprocess.STDOUT,
                                  env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        from uptime_kuma_api import MonitorType
        api = api_kuma()
        time.sleep(max(0, t0 - time.time()))
        R["monitores"] = {}
        for s, url in MONITORES.items():
            r = api.add_monitor(type=MonitorType.HTTP, name="%s GET /" % s, url=url, interval=intervalo, retryInterval=intervalo, maxretries=0)
            R["monitores"][s] = r["monitorID"]
        R["monitoreo_activado"] = iso()
        api.disconnect()
        log("EVENTO monitoreo activado: Kuma %s, sondeo cada %s s, %d chequeos esperados por servicio" % (R["monitores"], intervalo, duracion // intervalo), True)
        foto("linea_base", "Linea base", login_primero=True)

        acciones = [
            ("actualizar", actualizar),
            ("volver", volver_atras),
            ("api", lambda: caida("caida_api", BE, "caida provocada de la API", "03_caida_api", 5, ["API /", "API datos (GET /tipo-examen)"])),
            ("bd", lambda: caida("caida_bd", PG, "caida provocada de la base de datos", "04_caida_bd", 5, ["BD (select 1)", "API datos (GET /tipo-examen)"])),
            ("fin", None)]
        proximo_avance = t0 + cada_avance
        for nombre, accion in acciones:
            objetivo = t0 + (duracion if nombre == "fin" else agenda[nombre])
            while time.time() < objetivo:
                if time.time() >= proximo_avance:
                    avance(t0, duracion)
                    while proximo_avance <= time.time():
                        proximo_avance += cada_avance
                time.sleep(min(1.0, max(0.05, objetivo - time.time())))
            if accion:
                try:
                    accion()
                except Exception as ex:
                    R["errores"].append({"hora": iso(), "paso": nombre, "error": str(ex)[:1500]})
                    log("ERROR en el paso %s: %s" % (nombre, ex), True)
                    guardar()
        R["fin_prueba"] = iso(t0 + duracion)
        sondeo.wait(timeout=intervalo + 60)
        exportar()
        R["desfase_reloj"].append(desfase_reloj())
        R["eventos_energia"] = eventos_de_energia(R["inicio_prueba"], iso())
        R["fin_script"] = iso()
        guardar()
        sh(["docker", "stop", KUMA])
    except Exception as ex:
        R["errores"].append({"hora": iso(), "paso": "general", "error": str(ex)[:1500]})
        log("ERROR que detiene la prueba: %s" % ex, True)
        guardar()
        if sondeo and sondeo.poll() is None:
            sondeo.terminate()
        raise
    finally:
        desvelo.liberar()


def main():
    global OUT, LOGS, R
    ap = argparse.ArgumentParser(description="CP-24")
    ap.add_argument("--ensayo", action="store_true")
    ap.add_argument("--informe", action="store_true")
    ap.add_argument("--salida")
    a = ap.parse_args()
    if a.ensayo and not a.salida:
        ap.error("--ensayo requiere --salida (carpeta aparte, para no mezclar con la evidencia)")
    OUT = os.path.abspath(a.salida) if a.salida else BASE_CP24
    LOGS = os.path.join(OUT, "logs")
    if a.salida:
        qa.EVD = OUT
    if a.informe:
        R = json.load(open(os.path.join(OUT, "resultados_cp24.json"), encoding="utf8"))
    else:
        os.makedirs(OUT, exist_ok=True)
        if os.path.exists(os.path.join(OUT, "resultados_cp24.json")):
            viejo = os.path.join(OUT, "anterior_" + time.strftime("%Y%m%d_%H%M%S"))
            os.makedirs(viejo)
            for n in os.listdir(OUT):
                if n not in ("sondeo.py", "migracion.sql") and not n.startswith("anterior_"):
                    shutil.move(os.path.join(OUT, n), viejo)
            ev = os.path.join(qa.EVD, "CP-24.txt")
            if os.path.exists(ev):
                shutil.copy2(ev, viejo)
        os.makedirs(LOGS, exist_ok=True)
        ejecutar(a.ensayo)
    import cp24_informe
    cp24_informe.generar(R, OUT)
    if not a.informe:
        log("FIN CP-24. Informe en %s" % os.path.join(OUT, "INFORME_CP24.md"))


if __name__ == "__main__":
    main()
