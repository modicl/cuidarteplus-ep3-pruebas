"""Mide el tiempo de reloj de la ejecución automatizada de los casos CP-01 a CP-27 de Cuidarte+.

Uso (desde cualquier carpeta):
  python medir_tiempos.py principal --levantar    CP-01 a CP-23 (con docker-compose down -v y up -d antes)
  python medir_tiempos.py principal --casos CP-05,CP-06
  python medir_tiempos.py cp25                    CP-25, partes A a G (unos 46 min o más)
  python medir_tiempos.py informe                 regenera el .md y el .csv con lo medido
  python medir_tiempos.py restaurar               devuelve resultados/ al estado del respaldo

No modifica los scripts de los casos. Antes de ejecutar copia resultados/ a una carpeta fuera del
proyecto (../../respaldo_medicion_tiempos) y al terminar la restaura. Las salidas nuevas que
generan los scripts quedan en esa carpeta, en salidas/.
"""
import argparse, csv, datetime, hashlib, json, os, platform, re, shutil, subprocess, sys, threading, time

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "CodigoFuenteETB")
WORK = os.path.join(os.path.dirname(PROJ), "respaldo_medicion_tiempos")
BACKUP = os.path.join(WORK, "respaldo_resultados")
LOGS = os.path.join(WORK, "logs")
TMP = os.path.join(WORK, "tmp")
STORE = os.path.join(WORK, "mediciones.json")
REVIEW = os.path.join(WORK, "notas_revision.json")
MANIFEST = os.path.join(WORK, "manifiesto_antes.json")
OWN = {"medir_tiempos.py", "tiempos_automatizacion.md", "tiempos_automatizacion.csv"}
PG = "cuidarteplus-postgres-et"
QAB = r"C:\Users\Villa\qa-browsers"
GIT_BIN = r"C:\Program Files\Git\usr\bin"

ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", PYTHONUNBUFFERED="1")
if os.path.isdir(GIT_BIN):
    # cp09, cp17, cp20 y cp23 llaman a grep, wc, tail y head. Se agrega al final del PATH.
    ENV["PATH"] = ENV["PATH"] + os.pathsep + GIT_BIN


# ---------------------------------------------------------------- utilidades
def now():
    return datetime.datetime.now().isoformat(sep=" ", timespec="seconds")


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def sh(cmd, check=False, timeout=600, cwd=PROJ):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8", errors="replace",
                       timeout=timeout, cwd=cwd, env=dict(ENV, MSYS_NO_PATHCONV="1"))
    if check and r.returncode != 0:
        raise RuntimeError("falló %s: %s" % (" ".join(cmd), (r.stdout + r.stderr)[-500:]))
    return r


def fmt(seconds):
    tenths = int(round(seconds * 10))
    m, rest = divmod(tenths, 600)
    return "%d min %s s" % (m, ("%.1f" % (rest / 10)).replace(".", ","))


def num(x):
    return ("%.1f" % x).replace(".", ",")


def load(path, default):
    if os.path.exists(path):
        with open(path, encoding="utf8") as f:
            return json.load(f)
    return default


def save_store(store):
    with open(STORE, "w", encoding="utf8") as f:
        json.dump(store, f, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- respaldo y restauración
def files_under(base, skip_dirs=("node_modules",)):
    for d, dirs, files in os.walk(base):
        dirs[:] = [x for x in dirs if x not in skip_dirs]
        for f in files:
            yield os.path.relpath(os.path.join(d, f), base).replace("\\", "/")


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_own(rel):
    return os.path.basename(rel) in OWN


def manifest():
    return {r: digest(os.path.join(PROJ, r)) for r in files_under(PROJ) if not is_own(r)}


def backup():
    os.makedirs(LOGS, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    ok = os.path.join(WORK, "respaldo_completo.ok")
    if os.path.exists(ok):
        say("Respaldo ya existente, no se sobrescribe:", BACKUP)
        return
    shutil.rmtree(BACKUP, ignore_errors=True)
    shutil.copytree(ROOT, BACKUP, ignore=shutil.ignore_patterns(*OWN))
    with open(MANIFEST, "w", encoding="utf8") as f:
        json.dump(manifest(), f, indent=1)
    open(ok, "w").write(now())
    say("Respaldo creado en", BACKUP)


def restore_files(label):
    """Guarda las salidas nuevas en salidas/<label> y deja resultados/ igual al respaldo."""
    if not os.path.exists(os.path.join(WORK, "respaldo_completo.ok")):
        say("No hay respaldo; no se restaura nada.")
        return
    out = os.path.join(WORK, "salidas", label + time.strftime("_%H%M%S"))
    orig = set(files_under(BACKUP, skip_dirs=()))
    cur = {r for r in files_under(ROOT, skip_dirs=()) if not is_own(r)}
    changed = new = missing = 0
    for rel in sorted(cur):
        src = os.path.join(ROOT, rel)
        differs = rel not in orig or digest(src) != digest(os.path.join(BACKUP, rel))
        if differs and "perfil_chromium" not in rel and not rel.endswith("_serie.csv"):
            os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
            shutil.copy2(src, os.path.join(out, rel))
        if rel not in orig:
            os.remove(src)
            new += 1
        elif differs:
            shutil.copy2(os.path.join(BACKUP, rel), src)
            changed += 1
        elif os.path.getmtime(src) != os.path.getmtime(os.path.join(BACKUP, rel)):
            shutil.copystat(os.path.join(BACKUP, rel), src)
    for rel in sorted(orig - cur):
        os.makedirs(os.path.dirname(os.path.join(ROOT, rel)), exist_ok=True)
        shutil.copy2(os.path.join(BACKUP, rel), os.path.join(ROOT, rel))
        missing += 1
    for d, dirs, files in os.walk(ROOT, topdown=False):
        rel = os.path.relpath(d, ROOT)
        if rel != "." and not os.listdir(d) and not os.path.isdir(os.path.join(BACKUP, rel)):
            os.rmdir(d)
    say("Restauración: %d modificados, %d nuevos eliminados, %d repuestos. Salidas en %s" % (changed, new, missing, out))
    before, after = load(MANIFEST, {}), manifest()
    diff = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    say("Diferencias del proyecto contra el manifiesto inicial:", diff if diff else "ninguna")


# ---------------------------------------------------------------- ambiente y base de datos
def wait_ready(limit=240):
    import requests
    end = time.time() + limit
    while time.time() < end:
        try:
            a = sh(["docker", "exec", PG, "psql", "-h", "127.0.0.1", "-U", "postgres", "-d", "cuidarteplus", "-Atc", "select count(*) from pacientes"])
            if a.returncode == 0 and requests.get("http://localhost:4445/", timeout=10).status_code == 200 \
                    and requests.get("http://localhost:3334/", timeout=10).status_code == 200:
                return
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError("El ambiente no quedó listo en %d s" % limit)


def ensure_db():
    """CP-23 borra la base; si quedó sin crear, se crea antes de cargar un respaldo."""
    sh(["docker", "exec", PG, "psql", "-U", "postgres", "-d", "postgres", "-c", "CREATE DATABASE cuidarteplus"])


def dump(name):
    sh(["docker", "exec", PG, "pg_dump", "-U", "postgres", "-Fc", "cuidarteplus", "-f", "/tmp/%s.dump" % name], check=True)


def undump(name):
    ensure_db()
    r = sh(["docker", "exec", PG, "pg_restore", "-U", "postgres", "-d", "cuidarteplus", "--clean", "--if-exists", "/tmp/%s.dump" % name])
    if r.returncode != 0:
        raise RuntimeError("pg_restore %s: %s" % (name, r.stderr[-400:]))
    wait_ready()


def restore_base():
    sys.path.insert(0, ROOT)
    import qa
    ensure_db()
    code, err = qa.restore()
    if code != 0:
        raise RuntimeError("No se pudo cargar base.dump: " + err)
    wait_ready()
    say("Estado base (base.dump) cargado")


def levantar():
    say("docker-compose down -v")
    sh(["docker-compose", "down", "-v"], check=True)
    say("docker-compose up -d")
    sh(["docker-compose", "up", "-d"], check=True, timeout=900)
    wait_ready()
    say("Ambiente listo")


def token(user):
    sys.path.insert(0, ROOT)
    import qa
    t = qa.login(user)
    if not t:
        raise RuntimeError("login falló: " + user)
    return t


# ---------------------------------------------------------------- ejecución medida
class Part:
    def __init__(self, name, cmd, shown, cwd=ROOT, env=None, ok=(0,), check=None, timeout=1800, prep=None, post=None):
        self.name, self.cmd, self.shown, self.cwd = name, cmd, shown, cwd
        self.env, self.ok, self.check, self.timeout = env or {}, ok, check, timeout
        self.prep, self.post = prep, post


def run_once(case, part, tag, markers=()):
    log = os.path.join(LOGS, "%s_%s_%s.log" % (case, re.sub(r"[^\w.-]+", "_", part.name), tag))
    cmd = part.cmd() if callable(part.cmd) else part.cmd
    marks, done = {}, threading.Event()
    with open(log, "wb") as f:
        started = now()
        t0 = time.perf_counter()
        p = subprocess.Popen(cmd, cwd=part.cwd, env=dict(ENV, **part.env), stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)

        def watch():
            while not done.is_set():
                with open(log, "rb") as g:
                    text = g.read()
                for m in markers:
                    if m not in marks and m.encode("utf8") in text:
                        marks[m] = time.perf_counter() - t0
                done.wait(0.05)

        w = threading.Thread(target=watch, daemon=True)
        if markers:
            w.start()
        timed_out = False
        try:
            code = p.wait(timeout=part.timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
            code = p.wait()
        seconds = time.perf_counter() - t0
        ended = now()
        done.set()
    text = open(log, "rb").read().decode("utf8", "replace")
    error = None
    if timed_out:
        error = "superó el tiempo máximo de %d s" % part.timeout
    elif part.ok is not None and code not in part.ok:
        tail = [l for l in text.strip().splitlines() if l.strip()]
        error = "código de salida %s: %s" % (code, tail[-1][:200] if tail else "(sin salida)")
    elif part.check:
        error = part.check(text)
    return {"parte": part.name, "comando": part.shown, "inicio": started, "fin": ended, "segundos": round(seconds, 3),
            "codigo": code, "error": error, "log": log, "marcas": marks, "notas": ""}, text


def run_part(case, part, tag, retry=True):
    """Ejecuta una parte. Si hay error de ejecución, vuelve al estado previo y reintenta una sola vez."""
    snap = re.sub(r"\W+", "_", "snap_%s_%s" % (case, part.name))
    if part.prep:
        part.prep()
    dump(snap)
    say(case, part.name, "->", part.shown)
    res, text = run_once(case, part, tag)
    if res["error"] and retry:
        say("  error de ejecución:", res["error"], "| se reintenta una vez")
        first = res
        undump(snap)
        if part.prep:
            part.prep()
        res, text = run_once(case, part, tag + "_reintento")
        res["notas"] = "Primer intento con error de ejecución (%s, %s s); este es el reintento." % (first["error"], num(first["segundos"]))
    say("  %s | código %s%s" % (fmt(res["segundos"]), res["codigo"], " | ERROR: " + res["error"] if res["error"] else ""))
    if part.post:
        part.post()
    return res


def py(script, *args, exe=None):
    return [exe or sys.executable, script] + list(args)


def simple(script, **kw):
    return Part(script, py(script), "python " + script, **kw)


# ---------------------------------------------------------------- definición de las partes
def zap_part(case, plan, openapi):
    d = os.path.join(TMP, "zap_" + case)

    def prep():
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        shutil.copy(os.path.join(BACKUP, "evidencia", "zap", openapi), d)
        text = open(os.path.join(BACKUP, "evidencia", "zap", plan), encoding="utf8").read()
        open(os.path.join(d, "plan_run.yaml"), "w", encoding="utf8").write(text.replace("__TOKEN__", token("qa_medico1")))

    def check(log):
        return None if any(f.endswith("_zap_reporte.json") for f in os.listdir(d)) else "ZAP no generó el reporte"

    img = "ghcr.io/zaproxy/zaproxy:stable"
    return Part("OWASP ZAP", ["docker", "run", "--rm", "-v", d + ":/zap/wrk:rw", img, "zap.sh", "-cmd", "-autorun", "/zap/wrk/plan_run.yaml"],
                "docker run --rm -v <tmp>:/zap/wrk:rw %s zap.sh -cmd -autorun /zap/wrk/plan_run.yaml (plan: %s)" % (img, plan),
                ok=(0, 2), check=check, prep=prep)


def nav_part(label, venv, kinds):
    exe = os.path.join(QAB, venv, "Scripts", "python.exe")
    return Part("cp18_nav.py " + label, py("cp18_nav.py", label, kinds, exe=exe),
                "<venv %s>/python cp18_nav.py %s %s" % (venv, label, kinds),
                env={"PLAYWRIGHT_BROWSERS_PATH": os.path.join(QAB, "br_" + venv)},
                check=lambda t: "un navegador no se pudo ejecutar" if "no se pudo ejecutar" in t else None)


def newman_part():
    d = os.path.join(TMP, "newman")

    def prep():
        sh([sys.executable, "build_cp19.py"], check=True, cwd=ROOT)
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        for f in ("coleccion_cp19.json", "_env_tmp.json"):
            shutil.copy(os.path.join(ROOT, "evidencia", "newman", f), d)
        os.remove(os.path.join(ROOT, "evidencia", "newman", "_env_tmp.json"))

    args = ["run", "coleccion_cp19.json", "-e", "_env_tmp.json", "--working-dir", "/datos",
            "--reporters", "cli,json", "--reporter-json-export", "/etc/newman/reporte_cp19.json"]
    return Part("Newman", ["docker", "run", "--rm", "-v", d + ":/etc/newman", "-v", os.path.join(ROOT, "datos") + ":/datos:ro", "postman/newman"] + args,
                "docker run --rm -v <tmp>:/etc/newman -v resultados/datos:/datos:ro postman/newman " + " ".join(args),
                ok=(0, 1), check=lambda t: None if "assertions" in t else "Newman no entregó el resumen", prep=prep)


def testssl_part(port, ip):
    return Part("testssl.sh %d" % port, ["docker", "run", "--rm", "drwetter/testssl.sh", "--ip", ip, "localhost:%d" % port],
                "docker run --rm drwetter/testssl.sh --ip %s localhost:%d" % (ip, port), ok=None,
                check=lambda t: None if re.search(r"Done \d{4}-\d\d-\d\d", re.sub(r"\x1b\[[0-9;]*m", "", t)) else "testssl.sh no terminó")


CADDY = "qa-caddy-medicion"


def start_caddy():
    sh(["docker", "rm", "-f", CADDY])
    sh(["docker", "run", "-d", "--name", CADDY, "-p", "3443:3443", "-p", "4443:4443", "-v",
        os.path.join(BACKUP, "evidencia", "tls", "Caddyfile") + ":/etc/caddy/Caddyfile:ro", "caddy:2"], check=True)
    time.sleep(8)
    r = sh(["docker", "run", "--rm", "nicolaka/netshoot", "getent", "ahostsv4", "host.docker.internal"], check=True)
    return r.stdout.split()[0]


def parts_for(case):
    n = int(case[3:])
    if case == "CP-12":
        # cp12_fix.py recarga la base varias veces: se repone el estado que dejó cp12.py para no alterar CP-13.
        return [simple("cp12.py"), simple("cp12_fix.py", prep=lambda: dump("cp12_estado"), post=lambda: undump("cp12_estado"))]
    if case == "CP-17":
        return [simple("cp17.py"), zap_part("CP-17", "plan_cp17.yaml", "openapi_cp17.json")]
    if case == "CP-18":
        return [simple("cp18.py"), nav_part("N", "pw1641", "chromium,firefox,webkit,msedge"), nav_part("N-1", "pw1630", "chromium,firefox,webkit")]
    if case == "CP-19":
        return [newman_part(), simple("cp19.py")]
    if case == "CP-21":
        ip = start_caddy()
        return [simple("cp21.py"), testssl_part(3443, ip), testssl_part(4443, ip), zap_part("CP-21", "plan_cp21.yaml", "openapi_cp21_get.json")]
    return [simple("cp%02d.py" % n)]


MAIN_CASES = ["CP-%02d" % i for i in range(1, 24)]
RESTORE_BEFORE = {"CP-01": "inicio de la fase 1", "CP-05": "como en la ejecución original", "CP-14": "inicio de la fase 2",
                  "CP-17": "después de CP-16", "CP-19": "como en la ejecución original"}
FIX_MARKS = ("CP-10 paso 2 repetido", "CP-13 paso 3 repetido")


def run_fix(store):
    """cp_fix.py reúne los pasos corregidos de CP-01, CP-10 y CP-13: se ejecuta una vez y se separa por sus marcas de salida."""
    restore_base()
    part = simple("cp_fix.py")
    say("cp_fix.py (pasos corregidos de CP-01, CP-10 y CP-13)")
    res, _ = run_once("CP-fix", part, "r1", markers=FIX_MARKS)
    if res["error"] or len(res["marcas"]) != 2:
        restore_base()
        first = res
        res, _ = run_once("CP-fix", part, "r1_reintento", markers=FIX_MARKS)
        res["notas"] = "Reintento tras error (%s)." % first["error"]
    say("  total %s | código %s | marcas %s" % (fmt(res["segundos"]), res["codigo"], res["marcas"]))
    store["cp_fix"] = res
    save_store(store)
    restore_base()


def fix_segment(store, case):
    f = store.get("cp_fix")
    if not f:
        return None
    seg = {"CP-01": 0, "CP-10": 1, "CP-13": 2}[case]
    if len(f["marcas"]) == 2:
        edges = [0.0, f["marcas"][FIX_MARKS[0]], f["marcas"][FIX_MARKS[1]], f["segundos"]]
        seconds, error = edges[seg + 1] - edges[seg], f["error"]
    else:
        seconds, error = 0.0, f["error"] or "no se encontraron las marcas de salida"
    return dict(f, parte="cp_fix.py (tramo %s)" % case, comando="python cp_fix.py (tramo de %s)" % case,
                segundos=round(seconds, 3), error=error, marcas={},
                notas="Tramo medido dentro de una sola ejecución de cp_fix.py; inicio y fin son los del proceso completo. " + f["notas"])


def run_cp23(rep_tag):
    first = Part("cp23.py", py("cp23.py"), "python cp23.py", ok=None)
    say("CP-23 cp23.py")
    dump("snap_CP_23")
    a, text = run_once("CP-23", first, rep_tag)
    interrupted = a["codigo"] != 0 and "Paso 4" in text
    parts = [a]
    if a["codigo"] == 0:
        a["notas"] = "Terminó completo; cp23b.py no fue necesario."
    elif interrupted:
        a["notas"] = "Interrupción esperada: tras DROP DATABASE la API se cae y el script se corta (igual que en la ejecución original); sigue cp23b.py."
        say("  cp23.py interrumpido en el paso 4 (esperado). Se espera a que Docker reinicie la API")
        time.sleep(10)
        b, _ = run_once("CP-23", simple("cp23b.py"), rep_tag)
        parts.append(b)
        say("  cp23b.py %s | código %s %s" % (fmt(b["segundos"]), b["codigo"], b["error"] or ""))
    else:
        a["error"] = "código de salida %s antes del paso 4" % a["codigo"]
        undump("snap_CP_23")
        retry, _ = run_once("CP-23", first, rep_tag + "_reintento")
        retry["notas"] = "Primer intento con error antes del paso 4; este es el reintento."
        parts = [retry]
    sh(["docker", "rm", "-f", "qa-api2", "qa-pg2"])
    try:
        wait_ready()
    except RuntimeError as ex:
        parts[-1]["notas"] += " " + str(ex)
    return parts


def run_case(store, case):
    notes = []
    if case in RESTORE_BEFORE:
        restore_base()
        notes.append("Se recargó el estado base (base.dump) antes del caso, %s." % RESTORE_BEFORE[case])
    dump("caso_inicio")
    reps = []
    try:
        if case == "CP-23":
            reps.append(run_cp23("r1"))
            notes.append("cp23.py recarga base.dump por sí mismo al empezar (incluido en su tiempo).")
        else:
            parts = parts_for(case)
            first = [run_part(case, p, "r1") for p in parts]
            seg = fix_segment(store, case) if case in ("CP-01", "CP-10", "CP-13") else None
            if seg:
                first.append(seg)
            elif case in ("CP-01", "CP-10", "CP-13"):
                notes.append("Falta el tramo de cp_fix.py.")
            reps.append(first)
            if sum(x["segundos"] for x in first) < 10 and not any(x["error"] for x in first):
                say(case, "dura menos de 10 s: se repite 2 veces más desde el mismo estado")
                for i in (2, 3):
                    undump("caso_inicio")
                    reps.append([run_part(case, p, "r%d" % i, retry=False) for p in parts] + ([seg] if seg else []))
                notes.append("Recargada la base antes de las repeticiones 2 y 3 (mismo estado inicial que la 1).")
    except Exception as ex:
        notes.append("Error del medidor: %s" % ex)
        say("ERROR", case, ex)
    finally:
        if case == "CP-21":
            sh(["docker", "rm", "-f", CADDY])
    store["casos"][case] = {"repeticiones": reps, "notas": notes}
    save_store(store)
    if case == "CP-23":
        restore_base()
        store["casos"][case]["notas"].append("Se recargó el estado base después del caso.")
        save_store(store)


def versions():
    def out(cmd, line=0):
        try:
            r = sh(cmd, timeout=120)
            return (r.stdout or r.stderr).strip().splitlines()[line]
        except Exception as ex:
            return "no disponible (%s)" % ex
    v = {"Sistema operativo": out(["powershell", "-NoProfile", "-Command", "$o=Get-CimInstance Win32_OperatingSystem; $o.Caption + ' ' + $o.Version"]),
         "Equipo": out(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name.Trim() + ', ' + [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB) + ' GB de RAM'"]),
         "Docker Engine": out(["docker", "version", "--format", "{{.Server.Version}} ({{.Server.Platform.Name}})"]),
         "Docker Compose": out(["docker-compose", "version", "--short"]),
         "Node.js (equipo)": out(["node", "--version"]),
         "Node.js (contenedor de la API)": out(["docker", "exec", "cuidarteplus-backend-et", "node", "--version"]),
         "Python": platform.python_version(),
         "PostgreSQL": out(["docker", "exec", PG, "psql", "-U", "postgres", "-V"]),
         "Newman": out(["docker", "run", "--rm", "postman/newman", "--version"]),
         "k6": out(["docker", "run", "--rm", "grafana/k6", "version"]),
         "OWASP ZAP": out(["docker", "run", "--rm", "ghcr.io/zaproxy/zaproxy:stable", "zap.sh", "-cmd", "-version"], -1),
         "Lighthouse": load(r"C:\Users\Villa\qa-lighthouse\node_modules\lighthouse\package.json", {}).get("version", "no disponible")}
    for label, exe in [("Playwright (casos, Python del sistema)", sys.executable),
                       ("Playwright N (CP-18 y CP-25 D)", os.path.join(QAB, "pw1641", "Scripts", "python.exe")),
                       ("Playwright N-1 (CP-18)", os.path.join(QAB, "pw1630", "Scripts", "python.exe"))]:
        v[label] = out([exe, "-c", "import importlib.metadata as m; print(m.version('playwright'))"])
    return v


def main_phase(args):
    backup()
    store = load(STORE, {"casos": {}})
    try:
        if args.levantar:
            levantar()
        wait_ready()
        cases = args.casos.split(",") if args.casos else MAIN_CASES
        store["versiones"] = versions()
        if any(c in cases for c in ("CP-01", "CP-10", "CP-13")) and (not args.casos or "cp_fix" not in store):
            run_fix(store)
        for c in cases:
            run_case(store, c)
        if not args.casos:
            say("Extra: ux_check.py (no cuenta como parte de ningún caso)")
            restore_base()
            res, _ = run_once("EXTRA", simple("ux_check.py"), "r1")
            say("  %s | código %s" % (fmt(res["segundos"]), res["codigo"]))
            store["extra_ux"] = res
            save_store(store)
    finally:
        restore_files("principal")
        report()


def cp25_phase(args):
    backup()
    store = load(STORE, {"casos": {}})
    notes, results = [], []
    folder = os.path.join(ROOT, "cp25")

    def k6_check(text):
        m = re.search(r"k6 salió con (\d+) en (\d+) s", text)
        if not m:
            return "no se encontró la línea final de k6"
        return None if m.group(1) in ("0", "99") else "k6 salió con %s" % m.group(1)

    try:
        wait_ready()
        for name, cpus, mem in [("cuidarteplus-backend-et", "1", "512m"), (PG, "1", "1g"), ("cuidarteplus-frontend-et", "0.5", "256m")]:
            sh(["docker", "update", "--cpus", cpus, "--memory", mem, "--memory-swap", mem, name], check=True)
        notes.append("Antes de medir se aplicaron con docker update los límites del informe (API 1 CPU y 512 MiB, PostgreSQL 1 CPU y 1 GiB, frontend 0,5 CPU y 256 MiB).")
        wait_ready()
        plan = [("A", r) for r in "123"] + [("B", r) for r in "123"] + [("C", None), ("E", None), ("F", None), ("G", None)]
        for letter, rep in plan:
            a = [letter] + ([rep] if rep else [])
            p = Part("Parte %s%s" % (letter, " rep. " + rep if rep else ""), py("run.py", *a), "python run.py " + " ".join(a),
                     cwd=folder, check=k6_check, timeout=2400)
            say("CP-25", p.name)
            res, text = run_once("CP-25", p, "r1")
            if res["error"]:
                say("  error, se reintenta una vez:", res["error"])
                first = res
                res, text = run_once("CP-25", p, "reintento")
                res["notas"] = "Reintento; primer intento: %s (%s s)." % (first["error"], num(first["segundos"]))
            m = re.search(r"k6 salió con (\d+) en (\d+) s", text)
            if m:
                res["notas"] = ("k6: %s s, código %s (99 = umbral incumplido). " % (m.group(2), m.group(1)) + res["notas"]).strip()
            say("  %s | código %s %s %s" % (fmt(res["segundos"]), res["codigo"], res["notas"], res["error"] or ""))
            results.append(res)
            store["casos"]["CP-25"] = {"repeticiones": [results], "notas": notes}
            save_store(store)
        exe = os.path.join(QAB, "pw1641", "Scripts", "python.exe")
        d = Part("Parte D", py("parte_d.py", exe=exe), "<venv pw1641>/python parte_d.py", cwd=folder,
                 env={"PLAYWRIGHT_BROWSERS_PATH": os.path.join(QAB, "br_pw1641")})
        res = run_part("CP-25", d, "r1")
        results.append(res)
    except Exception as ex:
        notes.append("Error del medidor: %s" % ex)
        say("ERROR", ex)
    finally:
        if results:
            store["casos"]["CP-25"] = {"repeticiones": [results], "notas": notes}
            save_store(store)
        say("Se recrean los contenedores para quitar los límites")
        sh(["docker-compose", "up", "-d", "--force-recreate"], timeout=900)
        try:
            wait_ready()
            restore_base()
        except Exception as ex:
            say("No se pudo dejar el estado base:", ex)
        restore_files("cp25")
        report()


# ---------------------------------------------------------------- informe
TOOLS = {
    "CP-01": "Python requests + Playwright (Chromium)", "CP-02": "Python requests + Playwright (Chromium)",
    "CP-03": "requests + Playwright + psql", "CP-04": "requests + Playwright", "CP-05": "requests + Playwright + psql",
    "CP-06": "requests + Playwright + psql", "CP-07": "requests + Playwright + psql", "CP-08": "requests + Playwright + psql",
    "CP-09": "requests + Playwright + psql + SHA-256", "CP-10": "requests + Playwright + psql + SHA-256",
    "CP-11": "requests + Playwright + psql", "CP-12": "requests + Playwright + psql + pg_restore",
    "CP-13": "requests + Playwright + psql", "CP-14": "requests + jsonwebtoken (Node.js)", "CP-15": "requests + psql",
    "CP-16": "requests + psql + jsonwebtoken", "CP-17": "requests + Playwright + psql + OWASP ZAP",
    "CP-18": "Playwright (Chromium, Firefox, WebKit, Edge)", "CP-19": "Newman + requests + Playwright",
    "CP-20": "requests + psql + docker logs", "CP-21": "requests + Playwright + tcpdump + npm audit + testssl.sh + ZAP",
    "CP-22": "requests + psql + pg_dump/pg_restore + grep", "CP-23": "pg_dump/pg_restore + Docker + requests",
    "CP-24": "Uptime Kuma", "CP-25": "k6 + Lighthouse + Playwright", "CP-26": "Playwright + Safari manual en iPhone",
    "CP-27": "axe-core + Lighthouse + cuestionario SUS manual",
}
NO_SCRIPT = {
    "CP-24": "Monitoreo de 72 horas con Uptime Kuma y actualización con migración: no hay script en resultados/ y Uptime Kuma no se levanta con este proyecto.",
    "CP-26": "No hay script de CP-26 (cp18_nav.py pertenece a CP-18). Falta además la parte manual en Safari de iPhone.",
    "CP-27": "No hay script de la parte A (axe-core y Lighthouse sobre accesibilidad; axe-core no está instalado). El cuestionario SUS es manual.",
}
DIFFERENCES = [
    "El README.md solo explica cómo levantar el sistema con Docker; no indica comandos ni herramientas por caso. Los comandos se dedujeron de los scripts, sus comentarios de uso, run_cp18_nav.sh, cp25/seq.sh, los logs de resultados/evidencia/ y el informe (informe_texto.txt, anexos_datos.py).",
    "docker-compose up -d sobre un volumen nuevo solo carga la semilla: faltan las cuentas y datos de prueba. Antes de medir se cargó resultados/base.dump (qa.restore()), fuera de los tiempos.",
    "La base se recargó en los puntos que describe el informe (antes de las fases 1 y 2, antes de CP-05 y CP-19, después de CP-16 y de CP-23). Se recargó con pg_restore, sin reiniciar contenedores.",
    "Entorno de los subprocesos: PYTHONIOENCODING=utf-8, PYTHONDONTWRITEBYTECODE=1, PYTHONUNBUFFERED=1 y Git\\usr\\bin al final del PATH (varios scripts usan grep, wc, tail y head).",
    "Antes de las partes de CP-01 a CP-22 y de CP-25 D se toma un pg_dump para poder reintentar o repetir desde el mismo estado (fuera de los tiempos). En CP-25 A a G la recarga la hace run.py.",
    "Partes que no son un cpXX.py: cp_fix.py (CP-01, CP-10, CP-13), cp12_fix.py (CP-12), ZAP (CP-17 y CP-21), cp18_nav.py N y N-1 (CP-18), Newman (CP-19) y testssl.sh sobre un proxy Caddy (CP-21). El proxy, el token de ZAP y build_cp19.py son preparación y no se miden.",
    "ZAP, Newman y testssl.sh escribieron sus reportes en una carpeta temporal fuera del proyecto, con copias de los planes originales.",
    "cp19.py solo imprime el resumen guardado en evidencia/newman/resumen_cp19.txt; la ejecución real de Newman se mide como parte aparte.",
    "SonarQube (evidencia complementaria, no es un caso) no se ejecutó ni se midió. Tampoco cp25/parte_d_android2.py, la ejecución base de 1 usuario (run.py base) ni los pasos ad hoc sin script (prueba complementaria de CP-16 y captura de interfaz de la parte C de CP-25).",
    "Los scripts que recargan la base por dentro (cp12_fix.py, cp23.py, cp25/run.py y ux_check.py) incluyen esa recarga en su tiempo, porque no se pueden separar sin modificarlos.",
]


def verdict(casos, case):
    r = casos.get(case, {}).get("resultado", "")
    return r.split("<br>")[0].split(" (")[0] or "sin registro"


def report():
    store = load(STORE, {"casos": {}})
    review = load(REVIEW, {})
    casos = load(os.path.join(ROOT, "casos.json"), {})
    rows, detail, total, measured, unmeasured = [], [], 0.0, [], []
    for i in range(1, 28):
        case = "CP-%02d" % i
        data = store["casos"].get(case)
        extra = review.get("casos", {}).get(case, {})
        notes = []
        reps = [r for r in (data or {}).get("repeticiones", []) if r]
        if case in NO_SCRIPT:
            dur, secs, result = "-", "", "Sin script, no medido"
            notes.append(NO_SCRIPT[case])
            unmeasured.append((case, NO_SCRIPT[case]))
        elif not reps:
            dur, secs, result = "-", "", "Error de ejecución" if data else "Pendiente de ejecución"
            unmeasured.append((case, "Todavía no se ejecuta." if not data else " ".join(data["notas"])))
        else:
            totals = [sum(p["segundos"] for p in r) for r in reps]
            avg = sum(totals) / len(totals)
            dur, secs = fmt(avg), num(avg)
            total += avg
            measured.append(case)
            errors = ["%s: %s" % (p["parte"], p["error"]) for r in reps for p in r if p["error"]]
            if errors:
                result = "Error de ejecución"
                notes += errors
            else:
                result = "Ejecución completa. Veredicto registrado en casos.json: %s" % verdict(casos, case)
            if len(reps) > 1:
                notes.append("Promedio de %d ejecuciones; rango %s a %s s." % (len(totals), num(min(totals)), num(max(totals))))
            if case == "CP-25":
                groups = {}
                for p in reps[0]:
                    groups.setdefault(p["parte"].split()[1], []).append(p["segundos"])
                notes.append("Partes: " + "; ".join("%s = %s%s" % (k, fmt(sum(v)), " (%d rep.)" % len(v) if len(v) > 1 else "") for k, v in sorted(groups.items())) + ".")
                missing = set("ABCDEFG") - set(groups)
                if missing:
                    result = "Incompleto"
                    notes.append("Faltan las partes " + ", ".join(sorted(missing)) + ".")
            elif len(reps[0]) > 1:
                means = []
                for k, p in enumerate(reps[0]):
                    values = [r[k]["segundos"] for r in reps if k < len(r)]
                    means.append("%s = %s s" % (p["parte"], num(sum(values) / len(values))))
                notes.append("Partes: " + "; ".join(means) + ".")
            for n, r in enumerate(reps, 1):
                for p in r:
                    detail.append((case, n, p))
        if data and reps:
            notes += data["notas"]
            notes += [p["notas"] for p in reps[0] if p["notas"] and case != "CP-25"]
        if extra.get("resultado"):
            result += ". " + extra["resultado"]
        if extra.get("notas"):
            notes.append(extra["notas"])
        rows.append([case, TOOLS[case], dur, secs, result, " ".join(notes) or "-"])

    head = ["Caso", "Herramienta", "Duración (X min Y,Z s)", "Segundos", "Resultado del script", "Notas"]
    with open(os.path.join(ROOT, "tiempos_automatizacion.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(head)
        w.writerows(rows)

    def cell(x):
        return str(x).replace("|", "\\|").replace("\n", " ")

    m, s = divmod(int(round(total)), 60)
    md = ["# Tiempos de ejecución automatizada, Cuidarte+", "", "Generado: %s con resultados/medir_tiempos.py." % now(), ""]
    md += ["- " + x for x in review.get("resumen", [])] + ([""] if review.get("resumen") else [])
    md += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    md += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
    md += ["", "Los scripts no emiten un veredicto: \"Ejecución completa\" significa que corrieron sin error de ejecución. El veredicto (aprobó o falló) es el ya registrado en casos.json, que no se modificó.", ""]
    md += ["## Total", "", "- Casos medidos: %d (%s)." % (len(measured), ", ".join(measured) or "ninguno"),
           "- Total: **%s s**, equivalente a **%d min %d s**." % (num(total), m, s)]
    if "CP-25" in measured:
        p25 = sum(p["segundos"] for p in store["casos"]["CP-25"]["repeticiones"][0])
        a, b = divmod(int(round(total - p25)), 60)
        md.append("- Sin CP-25: %s s (%d min %d s)." % (num(total - p25), a, b))
    ux = store.get("extra_ux")
    if ux:
        md.append("- Fuera del total: ux_check.py (verificación automática de usabilidad, relacionada con CP-27 pero no es su parte A): %s, código de salida %s." % (fmt(ux["segundos"]), ux["codigo"]))
    md += ["", "## Casos sin medición", ""] + (["- **%s**: %s" % u for u in unmeasured] or ["- Ninguno."])
    md += ["", "## Versiones", "", "| Componente | Versión |", "|---|---|"]
    md += ["| %s | %s |" % (k, cell(v)) for k, v in store.get("versiones", {}).items()]
    md += ["", "## Diferencias entre esta ejecución y el README", ""] + ["- " + x for x in DIFFERENCES + review.get("diferencias", [])]
    md += ["", "## Detalle por parte y repetición", "",
           "| Caso | Rep. | Parte | Comando | Inicio | Fin | Segundos | Duración | Código de salida | Notas |", "|" + "---|" * 10]
    for case, n, p in detail:
        note = " ".join(x for x in [p["notas"], "ERROR: " + p["error"] if p["error"] else ""] if x) or "-"
        md.append("| " + " | ".join(cell(c) for c in [case, n, p["parte"], p["comando"], p["inicio"], p["fin"], num(p["segundos"]), fmt(p["segundos"]), p["codigo"], note]) + " |")
    with open(os.path.join(ROOT, "tiempos_automatizacion.md"), "w", encoding="utf8", newline="\n") as f:
        f.write("\n".join(md) + "\n")
    say("Informe generado: %d casos medidos, total %s" % (len(measured), fmt(total)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("fase", choices=["principal", "cp25", "informe", "restaurar"])
    ap.add_argument("--levantar", action="store_true", help="docker-compose down -v y up -d antes de medir")
    ap.add_argument("--casos", help="lista separada por comas, por ejemplo CP-05,CP-06")
    args = ap.parse_args()
    if args.fase == "principal":
        main_phase(args)
    elif args.fase == "cp25":
        cp25_phase(args)
    elif args.fase == "informe":
        report()
    else:
        restore_files("manual")
