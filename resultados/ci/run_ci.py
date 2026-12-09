#!/usr/bin/env python3
"""Etapa rápida de CI: ejecuta los casos de prueba que solo usan la API y comprueba que sus
resultados no cambien respecto de lo esperado para cada iteración.

Iteración 1 = CodigoFuenteB (resultados/evaluaciones, contenedores -ev, API en 4444).
Iteración 2 = CodigoFuenteETB (resultados/examen, contenedores -et, API en 4445).

Los scripts de cada caso (cpXX.py) no deciden aprobado o fallido: escriben evidencia en
evidencia/CP-XX.txt y una persona la interpreta. Este programa automatiza esa lectura:
  1. restaura la base de datos al estado base (base.dump) antes de cada caso;
  2. ejecuta el script del caso, sin modificarlo;
  3. extrae de la evidencia los indicadores definidos en indicadores.json (códigos HTTP, conteos,
     verdadero o falso) y los compara con esperado/iterN.json.

"Esperado" no significa "correcto": muchos casos documentan defectos conocidos del sistema (por
ejemplo, que un token firmado con la clave del README sea aceptado). El CI falla cuando un
resultado CAMBIA, ya sea para mejor o para peor, porque alguien debe revisarlo.

Uso:
  python resultados/ci/run_ci.py --iteracion 2                    ejecuta y compara
  python resultados/ci/run_ci.py --iteracion 2 --casos CP-15,CP-16
  python resultados/ci/run_ci.py --iteracion 1 --actualizar       guarda lo observado como nuevo esperado
  python resultados/ci/run_ci.py --iteracion 2 --desde-evidencia  no ejecuta nada: lee la evidencia ya guardada

Código de salida: 0 si todo coincide; 1 si algún indicador cambió o un script falló; 2 por mal uso.
"""
import argparse, json, os, re, shutil, subprocess, sys, time, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))

ITERACIONES = {
    1: {"nombre": "Iteración 1 (CodigoFuenteB)", "carpeta": os.path.join(RAIZ, "resultados", "evaluaciones"),
        "api": "http://localhost:4444", "bd": "cuidarteplus-postgres-ev"},
    2: {"nombre": "Iteración 2 (CodigoFuenteETB)", "carpeta": os.path.join(RAIZ, "resultados", "examen"),
        "api": "http://localhost:4445", "bd": "cuidarteplus-postgres-et"},
}


def esperar_api(url, segundos=180):
    t0 = time.time()
    while time.time() - t0 < segundos:
        try:
            with urllib.request.urlopen(url + "/", timeout=3) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(3)
    return False


def restaurar_base(cfg):
    """Deja la base de datos como en base.dump, igual que qa.restore() de los scripts."""
    env = dict(os.environ, MSYS_NO_PATHCONV="1")
    dump = os.path.join(cfg["carpeta"], "base.dump")
    subprocess.run(["docker", "cp", dump, cfg["bd"] + ":/tmp/base.dump"], check=True, env=env)
    r = subprocess.run(["docker", "exec", cfg["bd"], "pg_restore", "-U", "postgres", "-d", "cuidarteplus",
                        "--clean", "--if-exists", "/tmp/base.dump"], capture_output=True, text=True, env=env)
    if "FATAL" in r.stderr:
        raise RuntimeError("pg_restore falló: " + r.stderr[-300:])


def ejecutar_caso(cfg, caso, definicion, salida):
    """Corre el script del caso y devuelve (código de salida, segundos, ruta de la evidencia o None)."""
    evidencia = os.path.join(cfg["carpeta"], "evidencia", caso + ".txt")
    if os.path.exists(evidencia):
        os.remove(evidencia)  # evita leer evidencia vieja si el script falla antes de escribir
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable, definicion["script"]], cwd=cfg["carpeta"], env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        codigo, texto = r.returncode, r.stdout + "\n--- stderr ---\n" + r.stderr
    except subprocess.TimeoutExpired:
        codigo, texto = -1, "El script superó los 600 s."
    seg = round(time.time() - t0, 1)
    with open(os.path.join(salida, caso + ".consola.txt"), "w", encoding="utf-8") as f:
        f.write(texto)
    if os.path.exists(evidencia):
        shutil.copy(evidencia, os.path.join(salida, caso + ".txt"))
        return codigo, seg, evidencia
    return codigo, seg, None


def extraer(ruta, indicadores):
    """Devuelve {indicador: valor o None} aplicando cada expresión regular a la evidencia."""
    texto = open(ruta, encoding="utf-8", errors="replace").read() if ruta and os.path.exists(ruta) else ""
    out = {}
    for nombre, patron in indicadores.items():
        m = re.search(patron, texto)
        out[nombre] = m.group(1).strip() if m else None
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iteracion", type=int, choices=[1, 2], required=True)
    ap.add_argument("--casos", help="lista separada por comas, por ejemplo CP-15,CP-16 (por defecto, todos)")
    ap.add_argument("--actualizar", action="store_true", help="guarda lo observado como esperado de la iteración")
    ap.add_argument("--desde-evidencia", action="store_true", help="no ejecuta: lee la evidencia ya guardada")
    ap.add_argument("--salida", help="carpeta de salida (por defecto resultados/ci/salida/iterN)")
    a = ap.parse_args()

    cfg = ITERACIONES[a.iteracion]
    defs = json.load(open(os.path.join(AQUI, "indicadores.json"), encoding="utf-8"))["casos"]
    if a.casos:
        pedidos = [c.strip().upper() for c in a.casos.split(",")]
        desconocidos = [c for c in pedidos if c not in defs]
        if desconocidos:
            print("Casos desconocidos:", ", ".join(desconocidos), "| disponibles:", ", ".join(defs)); return 2
        defs = {c: defs[c] for c in pedidos}
    ruta_esperado = os.path.join(AQUI, "esperado", "iter%d.json" % a.iteracion)
    esperado = json.load(open(ruta_esperado, encoding="utf-8")) if os.path.exists(ruta_esperado) else {}
    salida = a.salida or os.path.join(AQUI, "salida", "iter%d" % a.iteracion)
    os.makedirs(salida, exist_ok=True)

    print("== %s | casos: %s" % (cfg["nombre"], ", ".join(defs)))
    if not a.desde_evidencia:
        if subprocess.run(["docker", "info"], capture_output=True).returncode != 0:
            print("Docker no está disponible. Abre Docker Desktop (o inicia el servicio) y vuelve a intentar."); return 1
        if not esperar_api(cfg["api"]):
            print("La API no responde en %s. ¿Está levantado el ambiente?" % cfg["api"]); return 1

    observado, filas, fallos = {}, [], 0
    for caso, d in defs.items():
        if a.desde_evidencia:
            codigo, seg, ruta = 0, 0.0, os.path.join(cfg["carpeta"], "evidencia", caso + ".txt")
            if not os.path.exists(ruta): ruta = None
        else:
            restaurar_base(cfg)
            codigo, seg, ruta = ejecutar_caso(cfg, caso, d, salida)
        vals = extraer(ruta, d["indicadores"])
        estado = "ok"
        if ruta is None or codigo != 0:
            estado = "error"; fallos += 1
        cambios = []
        for ind, val in vals.items():
            clave = "%s.%s" % (caso, ind)
            observado[clave] = val
            if a.actualizar:
                continue
            esp = esperado.get(clave)
            if val is None or esp is None or str(esp) != val:
                cambios.append((ind, esp, val))
        if cambios and estado == "ok":
            estado = "cambio"; fallos += 1
        filas.append((caso, d["nombre"], estado, seg, len(vals), cambios, codigo, ruta is not None))
        print("%-6s %-55s %-7s %6.1f s  %d indicadores" % (caso, d["nombre"], estado.upper(), seg, len(vals)))
        for ind, esp, val in cambios:
            print("         - %s: esperado %r, observado %r" % (ind, esp, val))

    if a.actualizar:
        nuevo = dict(esperado)
        nuevo.update({k: v for k, v in observado.items() if v is not None})
        os.makedirs(os.path.dirname(ruta_esperado), exist_ok=True)
        with open(ruta_esperado, "w", encoding="utf-8") as f:
            json.dump(dict(sorted(nuevo.items())), f, ensure_ascii=False, indent=1); f.write("\n")
        print("Esperado actualizado:", os.path.relpath(ruta_esperado, RAIZ), "(%d indicadores)" % len(nuevo))
        return 0

    md = ["## CI etapa rápida: %s" % cfg["nombre"], "",
          "| Caso | Prueba | Resultado | Indicadores | Segundos |", "|---|---|---|---|---|"]
    for caso, nombre, estado, seg, n, cambios, codigo, hay in filas:
        icono = {"ok": "OK", "cambio": "CAMBIÓ", "error": "ERROR"}[estado]
        md.append("| %s | %s | %s | %d | %s |" % (caso, nombre, icono, n, seg))
    for caso, nombre, estado, seg, n, cambios, codigo, hay in filas:
        if estado == "error":
            md += ["", "**%s: el script terminó con código %s%s.** Revisa `%s.consola.txt` en los artefactos."
                   % (caso, codigo, "" if hay else " y no escribió evidencia", caso)]
        for ind, esp, val in cambios:
            md.append("- %s `%s`: esperado `%s`, observado `%s`" % (caso, ind, esp, val))
    md += ["", "Un resultado que CAMBIÓ puede ser una mejora (se corrigió un defecto) o una regresión. "
           "Si el cambio es deliberado, actualiza el esperado con `--actualizar` y súbelo en el mismo PR."]
    texto = "\n".join(md) + "\n"
    open(os.path.join(salida, "resumen.md"), "w", encoding="utf-8").write(texto)
    resumen_gh = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumen_gh:
        open(resumen_gh, "a", encoding="utf-8").write(texto)
    print("\nResumen:", os.path.relpath(os.path.join(salida, "resumen.md"), RAIZ))
    print("RESULTADO:", "TODO COINCIDE" if fallos == 0 else "%d caso(s) con diferencias" % fallos)
    return 0 if fallos == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
