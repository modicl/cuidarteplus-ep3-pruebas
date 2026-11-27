"""Gráficos de CP-25 para la presentación de defensa (2730 x 990 px = 9,1 x 3,3 in a 300 dpi).
Solo lee la evidencia de resultados/evidencia/cp25/ y escribe PNG en resultados/evidencia/cp25/graficos/.

  python resultados/cp25/graficos.py

El script anterior de gráficos de hardware se conserva en graficos_hardware.py."""
import csv, gzip, json, os, re, datetime as dt
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, FixedLocator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVD = os.path.join(ROOT, "evidencia", "cp25")
OUT = os.path.join(EVD, "graficos")
os.makedirs(OUT, exist_ok=True)

AZUL, CELESTE, ROJO, GRIS = "#307FE2", "#8BB8E8", "#C62828", "#666666"
FUENTE = "Lato" if any(f.name == "Lato" for f in matplotlib.font_manager.fontManager.ttflist) else "sans-serif"
plt.rcParams.update({"font.family": FUENTE, "font.size": 12, "axes.labelsize": 12, "xtick.labelsize": 12, "ytick.labelsize": 12,
                     "legend.fontsize": 12, "figure.facecolor": "white", "axes.facecolor": "white", "axes.edgecolor": GRIS,
                     "axes.labelcolor": "#222222", "text.color": "#222222", "xtick.color": GRIS, "ytick.color": GRIS})
VERIF = []


def num(x, dec=0):
    """Formato del informe: coma decimal y punto de miles."""
    return f"{x:,.{dec}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def check(nombre, obtenido, esperado, ok):
    VERIF.append((nombre, obtenido, esperado, "OK" if ok else "DIFERENCIA"))


# ---------------------------------------------------------------- Gráfico 1
def p95(run):
    m = json.load(open(os.path.join(EVD, run + ".json"), encoding="utf8"))["metrics"]
    return {k[len("http_req_duration{op:"):-1]: v["p(95)"] for k, v in m.items() if k.startswith("http_req_duration{op:")}


A = [p95(f"A_run{i}") for i in (1, 2, 3)]
B = [p95(f"B_run{i}") for i in (1, 2, 3)]
OPS = [("POST\n/examenes", "post", "post"), ("PUT\n/examenes", "put", None), ("GET\n/pacientes/\n{id}", None, "get_paciente"),
       ("GET\n/examenes/\n{id}", "get", "get_examen"), ("DELETE\n/examenes/\n{id}", "delete", None), ("login", None, "login")]
UMBRAL = 300
fig, ax = plt.subplots(figsize=(9.1, 3.3), dpi=300)
w = 0.40
for i, (rot, ka, kb) in enumerate(OPS):
    for off, key, runs, col in ((-w / 2, ka, A, AZUL), (w / 2, kb, B, CELESTE)):
        if key is None:
            continue  # operación que esa parte no ejecuta: no se inventa un valor
        vals = [r[key] for r in runs]
        peor = max(vals)
        ax.bar(i + off, peor, w, color=col, edgecolor=ROJO if peor > UMBRAL else col, linewidth=2 if peor > UMBRAL else 0, zorder=3)
        if peor > 1000:  # barra alta: el valor va dentro para que no se solape con la barra vecina
            ax.text(i + off, peor * 0.7, num(peor), ha="center", va="top", rotation=90, fontsize=12, color="white", fontweight="bold", zorder=5)
        else:
            ax.text(i + off, peor * 1.25, num(peor), ha="center", va="bottom", fontsize=12, color="#222222", zorder=5)
ax.set_yscale("log")
ax.set_ylim(1, 60000)
ax.yaxis.set_major_locator(FixedLocator([1, 10, 100, 1000, 10000]))
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: num(v)))
ax.yaxis.set_minor_locator(FixedLocator([]))
ax.axhline(UMBRAL, color=ROJO, ls=":", lw=1.8, zorder=2)
ax.text(2.5, UMBRAL * 1.15, "Umbral NFR-PERF-1: 300 ms", color=ROJO, fontsize=12, ha="center", va="bottom")
ax.set_xticks(range(len(OPS)))
ax.set_xticklabels([o[0] for o in OPS])
ax.set_ylabel("Tiempo de respuesta p95 (ms)")
ax.grid(axis="y", color="#e6e6e6", zorder=0)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(handles=[Patch(color=AZUL, label="Parte A: 20 usuarios"), Patch(color=CELESTE, label="Parte B: 200 usuarios"),
                   Patch(facecolor="white", edgecolor=ROJO, linewidth=2, label="Supera el umbral")],
          loc="upper right", ncol=2, frameon=False, bbox_to_anchor=(1.0, 1.06), columnspacing=1.0, handletextpad=0.5)
fig.tight_layout(pad=0.4)
fig.savefig(os.path.join(OUT, "CP-25_grafico1_p95.png"), dpi=300, facecolor="white")
plt.close(fig)

# verificación de cifras (valores de referencia dados)
ref = {"POST A": ([5028, 5037, 5024], [r["post"] for r in A]), "PUT A": ([5035, 5024, 5030], [r["put"] for r in A])}
for k, (e, o) in ref.items():
    check(k + " p95 (3 repeticiones, ms)", [round(x) for x in o], e, [round(x) for x in o] == e)
g = [r["get"] for r in A]; d = [r["delete"] for r in A]
check("GET A p95 (ms), rango 19 a 21", [round(x) for x in g], "19-21", all(19 <= round(x) <= 21 for x in g))
check("DELETE A p95 (ms), rango 20 a 26", [round(x) for x in d], "20-26", all(20 <= round(x) <= 26 for x in d))
check("login B p95 (ms)", [round(r["login"]) for r in B], 6, all(round(r["login"]) == 6 for r in B))
check("GET B p95 (ms), get_paciente y get_examen", [round(r[k]) for r in B for k in ("get_paciente", "get_examen")], 4, all(round(r[k]) == 4 for r in B for k in ("get_paciente", "get_examen")))
check("POST B p95 (ms)", [round(r["post"]) for r in B], 5006, all(round(r["post"]) == 5006 for r in B))

# ---------------------------------------------------------------- Gráfico 2
vus, req, fail = [], {}, {}
W = 10
with gzip.open(os.path.join(EVD, "F_estres_serie.csv.gz"), "rt", encoding="utf8") as f:
    for row in csv.DictReader(f):
        m, ts = row["metric_name"], int(row["timestamp"])
        if m == "vus":
            vus.append((ts, float(row["metric_value"])))
        elif m == "http_reqs":
            req[ts // W] = req.get(ts // W, 0) + 1
        elif m == "http_req_failed":
            a = fail.setdefault(ts // W, [0, 0]); a[0] += float(row["metric_value"]); a[1] += 1
t0 = min(t for t, _ in vus)
tmin = lambda ts: (ts - t0) / 60
ks = sorted(req)
tw = [tmin(k * W + W / 2) for k in ks]
rps = [req[k] / W for k in ks]
err = [100 * fail[k][0] / fail[k][1] for k in ks]
# CPU de la API y de PostgreSQL durante F (docker stats, hora local)
cpu = {"backend": [], "postgres": []}
with open(os.path.join(EVD, "F_estres_recursos.csv"), encoding="utf8") as f:
    for r in csv.DictReader(f):
        h = dt.datetime.strptime(r["hora"], "%H:%M:%S").time()
        ts = dt.datetime.combine(dt.datetime.fromtimestamp(t0).date(), h).timestamp()
        cpu["backend" if "backend" in r["contenedor"] else "postgres"].append((tmin(ts), float(r["cpu"].strip("%"))))

fig, (ax, ax2) = plt.subplots(2, 1, figsize=(9.1, 3.3), dpi=300, sharex=True, gridspec_kw={"height_ratios": [2.6, 1.15], "hspace": 0.12})
ax.step([tmin(t) for t, _ in vus], [v for _, v in vus], where="post", color=AZUL, lw=2, label="Usuarios virtuales")
ax.plot(tw, rps, color=CELESTE, lw=2, label="Solicitudes/s")
ax.set_ylim(0, 1000)
ax.set_yticks([0, 200, 400, 600, 800, 1000])
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: num(v)))
ax.set_ylabel("Usuarios virtuales\ny solicitudes/s", labelpad=4)
ax.grid(color="#e6e6e6")
axr = ax.twinx()
axr.plot(tw, err, color=ROJO, lw=2, label="Errores (%)")
axr.set_ylim(0, 5)
axr.set_yticks([0, 1, 2, 3, 4, 5])
axr.yaxis.set_major_formatter(FuncFormatter(lambda v, _: num(v)))
axr.set_ylabel("Errores (%)", color=ROJO)
axr.tick_params(axis="y", colors=ROJO)
for s in (ax, axr):
    s.spines[["top"]].set_visible(False)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = axr.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper left", ncol=1, frameon=True, framealpha=0.9, edgecolor="none", borderpad=0.3, labelspacing=0.15)
ax2.plot(*zip(*cpu["backend"]), color=AZUL, lw=1.8, label="CPU API")
ax2.plot(*zip(*cpu["postgres"]), color=CELESTE, lw=1.8, label="CPU PostgreSQL")
ax2.set_ylim(0, 100)
ax2.set_yticks([0, 50, 100])
ax2.set_ylabel("CPU (%)", labelpad=4)
ax2.set_xlabel("Tiempo desde el inicio de la prueba (min)")
ax2.xaxis.set_major_formatter(FuncFormatter(lambda v, _: num(v)))
ax2.grid(color="#e6e6e6")
ax2.spines[["top", "right"]].set_visible(False)
ax2.legend(loc="center right", ncol=1, frameon=True, framealpha=0.9, edgecolor="none", borderpad=0.2, columnspacing=1.0, handlelength=1.4)
ax2.set_xlim(0, max(tw) + 0.2)
fig.subplots_adjust(left=0.135, right=0.925, top=0.97, bottom=0.2)
fig.savefig(os.path.join(OUT, "CP-25_grafico2_usuarios_errores.png"), dpi=300, facecolor="white")
plt.close(fig)

# verificación de cifras del gráfico 2
nreq = sum(req.values())
check("Solicitudes totales de la parte F", nreq, 306556, nreq == 306556)
check("Usuarios virtuales máximos", max(v for _, v in vus), 400, max(v for _, v in vus) == 400)
check("Errores máximos en ventanas de 10 s (%)", round(max(err), 3), 0, max(err) == 0)
check("Pico de solicitudes por segundo (ventanas de 10 s), referencia 'unas 850'", round(max(rps)), "~850", abs(max(rps) - 850) / 850 <= 0.03)
check("CPU máxima de la API (%)", max(v for _, v in cpu["backend"]), 86.6, round(max(v for _, v in cpu["backend"]), 1) == 86.6)
check("CPU máxima de PostgreSQL (%)", max(v for _, v in cpu["postgres"]), 44.8, round(max(v for _, v in cpu["postgres"]), 1) == 44.8)

with open(os.path.join(OUT, "verificacion.txt"), "w", encoding="utf8") as f:
    f.write(f"Fuente tipográfica usada: {FUENTE}\n")
    for n, o, e, s in VERIF:
        f.write(f"{s:10s} {n}: obtenido {o} | referencia {e}\n")
print(open(os.path.join(OUT, "verificacion.txt"), encoding="utf8").read())
