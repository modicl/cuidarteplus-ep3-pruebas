"""CP-24: calculos de disponibilidad, criterios de aceptacion e INFORME_CP24.md.

Lo llama cp24.py. Solo lee los datos guardados (resultados_cp24.json, sondeo.csv, kuma_heartbeat.csv);
todo numero del informe sale de ellos, salvo la estimacion del tiempo manual, que va marcada como tal.
"""
import csv, datetime, json, os

SERVICIOS = ["API", "WEB"]
SIN = "no medido"
MES_MIN = 30 * 24 * 60
ESTIMACION_MANUAL = [  # (actividad, minutos estimados, dentro de la ventana de observacion)
    ("Preparar Uptime Kuma y los dos monitores", 25, False),
    ("Restaurar el estado base y verificar login y descarga", 10, False),
    ("Línea base: contar las filas de cada tabla y calcular el SHA-256", 10, True),
    ("Actualización: aviso, respaldo, detener, construir, migrar, levantar y cronometrar", 20, True),
    ("Comparar filas y SHA-256, probar login y descarga", 10, True),
    ("Volver atrás y verificar", 20, True),
    ("Dos caídas provocadas: ejecutar, cronometrar y verificar", 20, True),
    ("Exportar los datos de Uptime Kuma y tomar capturas", 15, False),
    ("Calcular disponibilidad y proyección, y redactar el resultado", 45, False),
]


def ep(texto):
    return datetime.datetime.fromisoformat(texto).timestamp()


def hora(texto):
    if texto is None:
        return SIN
    if isinstance(texto, (int, float)):
        d = datetime.datetime.fromtimestamp(texto)
    else:
        d = datetime.datetime.fromisoformat(texto)
    return d.strftime("%Y-%m-%d %H:%M:%S")


def n(x, dec=2):
    if x is None:
        return SIN
    if isinstance(x, int):
        return str(x)
    return ("%.*f" % (dec, x)).replace(".", ",")


def dur(s):
    if s is None:
        return SIN
    s = int(round(s))
    return "%d h %02d min %02d s" % (s // 3600, s % 3600 // 60, s % 60)


def tabla(cabecera, filas):
    t = ["| " + " | ".join(cabecera) + " |", "|" + "---|" * len(cabecera)]
    t += ["| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ") for c in f) + " |" for f in filas]
    return "\n".join(t) + "\n"


# ---------------------------------------------------------------- datos
def ventanas(R):
    v = []
    for clave, nombre in (("actualizacion", "ventana de actualización"), ("volver_atras", "ventana de volver atrás")):
        d = R.get(clave, {})
        if d.get("inicio_ventana") and d.get("fin_ventana"):
            v.append((nombre, ep(d["inicio_ventana"]), ep(d["fin_ventana"])))
    for clave, nombre in (("caida_api", "caída provocada de la API"), ("caida_bd", "caída provocada de la base de datos")):
        d = R.get(clave, {})
        if d.get("hora") and d.get("fin"):
            v.append((nombre, ep(d["hora"]), ep(d["fin"])))
    return v


def leer_sondeo(carpeta):
    ruta = os.path.join(carpeta, "sondeo.csv")
    if not os.path.exists(ruta):
        return []
    return [(ep(f["marca_de_tiempo"]), f["servicio"], f["codigo_http"] == "200", "HTTP " + f["codigo_http"]) for f in csv.DictReader(open(ruta, encoding="utf8"))]


def leer_kuma(carpeta):
    ruta = os.path.join(carpeta, "kuma_heartbeat.csv")
    if not os.path.exists(ruta):
        return []
    filas = []
    for f in csv.DictReader(open(ruta, encoding="utf8")):
        t = datetime.datetime.fromisoformat(f["time"]).replace(tzinfo=datetime.timezone.utc).timestamp()
        filas.append((t, f["name"].split()[0], f["status"] == "1", f["msg"]))
    return filas


def estadistica(R, filas, servicio):
    t0 = ep(R["inicio_prueba"])
    fin = t0 + R["duracion_prevista_s"]
    paso = R["intervalo_s"]
    datos = sorted(x for x in filas if x[1] == servicio and t0 - 1 <= x[0] < fin)
    vs = ventanas(R)

    def motivo(t):
        return next((nombre for nombre, a, b in vs if a <= t <= b), None)

    excluidos = {}
    for x in datos:
        m = motivo(x[0])
        if m:
            e = excluidos.setdefault(m, [0, 0])
            e[0] += 1
            e[1] += 0 if x[2] else 1
    incluidos = [x for x in datos if not motivo(x[0])]
    r = {"esperados": int(R["duracion_prevista_s"] // paso), "registrados": len(datos), "fallidos": sum(not x[2] for x in datos),
         "excluidos": excluidos, "n_excluidos": len(datos) - len(incluidos), "incluidos": len(incluidos), "fallidos_incluidos": sum(not x[2] for x in incluidos)}
    r["con"] = 100.0 * (r["incluidos"] - r["fallidos_incluidos"]) / r["incluidos"] if r["incluidos"] else None
    r["sin"] = 100.0 * (r["registrados"] - r["fallidos"]) / r["registrados"] if r["registrados"] else None
    r["caida_min_con"] = r["fallidos_incluidos"] * paso / 60 if r["incluidos"] else None
    r["caida_min_sin"] = r["fallidos"] * paso / 60 if r["registrados"] else None
    caidas, actual = [], None
    for x in datos:
        if not x[2]:
            if actual is None:
                actual = {"inicio": x[0], "chequeos": 0, "detalle": x[3], "motivo": motivo(x[0]) or "fuera de ventanas"}
            actual["chequeos"] += 1
        elif actual:
            actual.update(fin=x[0], duracion=x[0] - actual["inicio"])
            caidas.append(actual)
            actual = None
    if actual:
        actual.update(fin=None, duracion=None)
        caidas.append(actual)
    r["caidas"] = caidas
    huecos = [(a[0], b[0]) for a, b in zip(datos, datos[1:]) if b[0] - a[0] > 1.5 * paso]
    r["huecos"] = huecos
    return r


def medidas_directas(R, servicio):
    """Cortes medidos con el muestreo de 0,25 s durante las ventanas y las caidas provocadas."""
    clave = "API /" if servicio == "API" else "WEB"
    cortes = []
    for k, nombre in (("actualizacion", "actualización"), ("volver_atras", "volver atrás")):
        d = R.get(k, {})
        s = d.get("sin_servicio_s", {}).get(servicio)
        if s is not None:
            cortes.append((nombre, d["inicio_sin_servicio"], s))
    for k, nombre in (("caida_api", "caída provocada de la API"), ("caida_bd", "caída provocada de la base de datos")):
        d = R.get(k, {}).get("servicios", {}).get(clave)
        if d and d["fallo_observado"] and d["vuelve"]:
            cortes.append((nombre, d["primer_fallo"], ep(d["vuelve"]) - ep(d["primer_fallo"])))
    return cortes


# ---------------------------------------------------------------- criterios
def limpio(c):
    return bool(c) and not c["filas_distintas"] and not c["huellas_distintas"] and c["sha_bd_igual"] and c["sha_descarga_igual"]


def recuperacion(R, clave, objetivos):
    d = R.get(clave, {})
    if "servicios" not in d:
        return None, "%s: %s" % (clave, SIN)
    partes, ok = [], d["automatica"]
    for k in objetivos:
        s = d["servicios"][k]
        if s["segundos_desde_comando"] is None and not s["fallo_observado"]:
            partes.append("%s sin fallo observado" % k)
            ok = ok and d["reinicios"][d["contenedor"]] > 0
        elif s["segundos_desde_comando"] is None:
            partes.append("%s no volvió" % k)
            ok = False
        else:
            partes.append("%s %s s" % (k, n(s["segundos_desde_comando"])))
            ok = ok and s["segundos_desde_comando"] <= 60
    return ok, "%s (%s)" % (", ".join(partes), "automática" if d["automatica"] else "con intervención manual")


def criterios(R, est):
    res = []
    u, v = R.get("actualizacion", {}), R.get("volver_atras", {})
    base = R.get("fotos", {}).get("linea_base")
    # 1
    c = u.get("comparacion")
    if c is None or not u.get("completada"):
        res.append(("1. No se pierde ni altera ninguna fila en la actualización", None if c is None else False,
                    "La actualización no se completó." if u else SIN))
    else:
        total = sum(base["filas"].values())
        res.append(("1. No se pierde ni altera ninguna fila en la actualización", limpio(c),
                    "%d tablas, %d filas en la línea base; tablas con distinta cantidad: %d; tablas con distinta huella md5: %d; SHA-256 de DOC_A1 igual: %s"
                    % (len(base["filas"]), total, len(c["filas_distintas"]), len(c["huellas_distintas"]), "sí" if c["sha_bd_igual"] and c["sha_descarga_igual"] else "no")))
    # 2
    s = u.get("sin_servicio_total_s")
    res.append(("2. Tiempo sin servicio de la actualización de 30 min o menos", None if s is None else s <= 1800,
                SIN if s is None else "%s s sin servicio (%s min)" % (n(s), n(s / 60))))
    # 3
    c = v.get("comparacion")
    if c is None or not v.get("completado"):
        res.append(("3. Volver atrás funciona", None if not v else False, "No se completó." if v else SIN))
    else:
        f = R["fotos"]["despues_volver_atras"]
        a = f["acceso"]
        imagenes = v.get("imagenes_despues") == u.get("imagenes_antes")
        ok = (limpio(c) and not f["columna_eliminado_en"] and f["columnas"] == base["columnas"] and a["login_http"] == 200 and a["descarga_http"] == 200 and imagenes)
        res.append(("3. Volver atrás funciona", ok,
                    "Filas y huellas iguales a la línea base: %s; columna eliminado_en presente: %s; esquema igual: %s; imágenes de la versión anterior: %s; login HTTP %s; descarga HTTP %s; SHA-256 igual: %s"
                    % ("sí" if not c["filas_distintas"] and not c["huellas_distintas"] else "no", "sí" if f["columna_eliminado_en"] else "no",
                       "sí" if f["columnas"] == base["columnas"] else "no", "sí" if imagenes else "no", a["login_http"], a["descarga_http"],
                       "sí" if c["sha_descarga_igual"] else "no")))
    # 4
    partes, estados = [], []
    for fuente, datos in est.items():
        for serv in SERVICIOS:
            e = datos[serv]
            if e["con"] is None:
                estados.append(None)
                partes.append("%s %s: %s" % (fuente, serv, SIN))
            else:
                estados.append(e["con"] >= 99.5 and e["caida_min_con"] <= 0.9)
                partes.append("%s %s: %s %% (%d fallidos de %d, %s min)" % (fuente, serv, n(e["con"]), e["fallidos_incluidos"], e["incluidos"], n(e["caida_min_con"])))
    ok4 = False if False in estados else (None if None in estados else True)
    res.append(("4. Disponibilidad de 99,5 % o más (0,9 min de caída como máximo en 3 h), sin actualización, volver atrás ni caídas provocadas", ok4, "; ".join(partes)))
    # 5
    a_ok, a_txt = recuperacion(R, "caida_api", ["API /", "API datos (GET /tipo-examen)"])
    b_ok, b_txt = recuperacion(R, "caida_bd", ["BD (select 1)", "API datos (GET /tipo-examen)"])
    ok5 = False if False in (a_ok, b_ok) else (None if None in (a_ok, b_ok) else True)
    res.append(("5. Recuperación automática en 60 s o menos después de cada caída", ok5,
                "API: %s [%s]. Base de datos: %s [%s]" % (a_txt, marca(a_ok), b_txt, marca(b_ok))))
    return res


def marca(ok):
    return SIN if ok is None else ("Cumple" if ok else "No cumple")


def resultado_global(cr):
    if any(c[1] is False for c in cr):
        return "FALLA"
    if any(c[1] is None for c in cr):
        return "NO CONCLUYENTE (hay criterios no medidos)"
    return "APRUEBA"


def hallazgos(R, est, carpeta):
    h = []
    bd = R.get("caida_bd", {})
    if "servicios" in bd:
        reinicios = bd["reinicios"]["cuidarteplus-backend-et"]
        raiz = bd["servicios"]["API /"]
        if reinicios > 0:
            extra = ""
            log_api = os.path.join(carpeta, "logs", "04_caida_bd_contenedor_api.log")
            if os.path.exists(log_api):
                lineas = [l.strip() for l in open(log_api, encoding="utf8", errors="replace") if "Error: " in l]
                if lineas:
                    extra = " Línea de error en su log: `%s`." % lineas[0][:220]
            h.append("Al caer la base de datos, el proceso de la API terminó por un error no controlado y Docker lo reinició (reinicios: %d). La recuperación dependió de la política de reinicio: sin ella la API habría quedado detenida.%s" % (reinicios, extra))
        else:
            h.append("La API no se reinició al caer la base de datos (0 reinicios) y volvió a consultar la base por sí sola.")
        cortes = [c for f in est.values() for s in SERVICIOS for c in f[s]["caidas"] if c["motivo"] == "caída provocada de la base de datos"]
        datos = bd["servicios"]["API datos (GET /tipo-examen)"]
        if datos["fallo_observado"] and not cortes:
            h.append("Ni Uptime Kuma ni el sondeo registraron chequeos fallidos durante la caída de la base de datos, aunque en el muestreo de 0,25 s fallaron GET /tipo-examen%s. "
                     "El corte fue más corto que el intervalo de 60 s; además, GET / responde sin consultar la base, así que una falla de la base que no derribe la API no se vería en estos monitores."
                     % (" y GET /" if raiz["fallo_observado"] else ""))
    for clave, nombre in (("caida_api", "la API"), ("caida_bd", "la base de datos")):
        if R.get(clave, {}).get("automatica") is False:
            h.append("El contenedor de %s no se recuperó solo y hubo que iniciarlo a mano." % nombre)
    v, f = R.get("volver_atras", {}), R.get("fotos", {}).get("despues_volver_atras")
    if f and "auditoria_antes_de_restaurar" in v:
        perdidas = v["auditoria_antes_de_restaurar"] - f["filas"]["auditoria"]
        if perdidas > 0:
            h.append("Volver atrás con pg_restore descarta lo escrito después del respaldo. Filas de auditoría perdidas: %d (login de verificación posterior a la actualización). "
                     "En un uso real se perderían también los datos clínicos ingresados en ese intervalo." % perdidas)
    u = R.get("actualizacion", {})
    if u.get("imagenes_antes") and u.get("imagenes_despues") and u["imagenes_antes"] != u["imagenes_despues"]:
        h.append("Reconstruir sin cambios de código produce imágenes distintas. El Dockerfile del frontend borra package-lock.json y ejecuta npm install, por lo que cada construcción sin caché puede resolver otras versiones de las dependencias. "
                 "Para volver atrás fue necesario conservar las imágenes anteriores con otra etiqueta.")
    demo = R.get("demo_kill", {}).get("docker_kill")
    if demo and not demo["corriendo_10s_despues"]:
        h.append("`docker kill` no activa restart unless-stopped: en la demostración el contenedor seguía detenido 10 s después (%d reinicios). Docker lo trata como una detención manual." % demo["reinicios"])
    fuera = [(fu, s, c) for fu, d in est.items() for s in SERVICIOS for c in d[s]["caidas"] if c["motivo"] == "fuera de ventanas"]
    for fu, s, c in fuera:
        h.append("Caída no provocada en %s según %s: desde %s, %d chequeo(s), detalle: %s." % (s, fu, hora(c["inicio"]), c["chequeos"], c["detalle"]))
    if R.get("compose_unless_stopped") != 3:
        h.append("docker-compose.yml declara restart: unless-stopped en %s servicios." % R.get("compose_unless_stopped"))
    return h


# ---------------------------------------------------------------- informe
def generar(R, carpeta):
    fuentes = {"Uptime Kuma": leer_kuma(carpeta), "Sondeo": leer_sondeo(carpeta)}
    est = {f: {s: estadistica(R, filas, s) for s in SERVICIOS} for f, filas in fuentes.items()} if R.get("inicio_prueba") else {}
    cr = criterios(R, est) if est else []
    glob = resultado_global(cr) if cr else "NO CONCLUYENTE (la prueba no llegó a iniciar)"
    fotos = R.get("fotos", {})
    u, v = R.get("actualizacion", {}), R.get("volver_atras", {})
    L = ["# CP-24: Disponibilidad del servicio y actualización con migración de datos segura", ""]
    if R.get("ensayo"):
        L += ["**ENSAYO CORTO PARA VALIDAR EL GUION. NO ES EVIDENCIA Y NO SE DEBE COPIAR AL INFORME.**", ""]
    L += ["**Resultado global: %s**" % glob, ""]

    # a
    L += ["## a. Ejecución y ambiente", ""]
    real = ep(R["fin_prueba"]) - ep(R["inicio_prueba"]) if R.get("fin_prueba") else None
    filas = [("Inicio de la observación", hora(R.get("inicio_prueba"))), ("Fin de la observación", hora(R.get("fin_prueba"))),
             ("Duración real de la observación", dur(real)), ("Monitoreo de Uptime Kuma detenido", hora(R.get("monitoreo_detenido"))),
             ("Inicio del guion (incluye preparación)", hora(R.get("inicio_script"))), ("Fin del guion", hora(R.get("fin_script"))),
             ("Intervalo de chequeo", "%s s" % R.get("intervalo_s")), ("Prevención de suspensión", R.get("sin_suspension", SIN))]
    filas += list(R.get("versiones", {}).items())
    des = R.get("desfase_reloj", [])
    if des:
        filas.append(("Desfase de reloj contenedor menos equipo", "; ".join("%s s (±%s) a las %s" % (n(d["segundos_contenedor_menos_equipo"], 3), n(d["incertidumbre_s"], 3), hora(d["hora"])) for d in des)))
    L += [tabla(["Dato", "Valor"], filas)]
    L += ["Contenedores de la aplicación con `restart: unless-stopped`: %s servicios en docker-compose.yml; política efectiva: %s."
          % (R.get("compose_unless_stopped"), ", ".join("%s = %s" % kv for kv in R.get("restart_policy", {}).items())), ""]
    if R.get("eventos_energia") is not None:
        L += ["Eventos de suspensión, reanudación o reinicio del sistema registrados durante la observación: %s."
              % (len(R["eventos_energia"]) and "; ".join(R["eventos_energia"]) or "ninguno"), ""]

    ruta = os.path.join(carpeta, "kuma_exportacion.json")
    if os.path.exists(ruta):
        mon = json.load(open(ruta, encoding="utf8"))["monitores"]
        L += ["Monitores de Uptime Kuma (intervalo %s s, sin reintentos): %s. `host.docker.internal` es la forma de llegar desde el contenedor a los mismos puertos publicados en localhost; el contenedor de Uptime Kuma estaba además en la red cuidarteplus-network. El sondeo usó http://localhost:4445/ y http://localhost:3334/ desde el equipo."
              % (R.get("intervalo_s"), "; ".join("%s en %s" % (m["nombre"], m["url"]) for m in mon.values())), ""]

    # b
    L += ["## b. Línea base y comparación", ""]
    puntos = [("linea_base", "Línea base"), ("despues_actualizar", "Después de actualizar"), ("despues_volver_atras", "Después de volver atrás"),
              ("despues_caida_api", "Después de la caída de la API"), ("despues_caida_bd", "Después de la caída de la BD")]
    hay = [(k, t) for k, t in puntos if k in fotos]
    tablas = sorted(fotos.get("linea_base", {}).get("filas", {}))
    base = fotos.get("linea_base", {})
    cuerpo = []
    for t in tablas:
        fila = [t]
        for k, _ in puntos[:3]:
            f = fotos.get(k)
            if not f:
                fila.append(SIN)
            elif k == "linea_base":
                fila.append(f["filas"].get(t, SIN))
            else:
                fila.append("%s (%s)" % (f["filas"].get(t, SIN), "huella igual" if f["huella"].get(t) == base["huella"].get(t) else "huella distinta"))
        cuerpo.append(fila)
    if tablas:
        cuerpo.append(["Total"] + [sum(fotos[k]["filas"].values()) if k in fotos else SIN for k, _ in puntos[:3]])
    cuerpo.append(["SHA-256 de DOC_A1 en la base"] + [fotos.get(k, {}).get("sha256_bd", SIN) for k, _ in puntos[:3]])
    cuerpo.append(["SHA-256 de DOC_A1 descargado por la API"] + [fotos.get(k, {}).get("acceso", {}).get("sha256") or SIN for k, _ in puntos[:3]])
    cuerpo.append(["Columna examen_medico.eliminado_en"] + [("presente, %s valores no nulos" % fotos[k].get("eliminado_en_no_nulos") if fotos[k]["columna_eliminado_en"] else "no existe") if k in fotos else SIN for k, _ in puntos[:3]])
    cuerpo.append(["Hora del conteo"] + [hora(fotos.get(k, {}).get("hora_conteo")) for k, _ in puntos[:3]])
    L += [tabla(["Tabla o dato"] + [t for _, t in puntos[:3]], cuerpo)]
    L += ["La huella es el md5 de todas las filas de cada tabla, calculado sobre las columnas que existían en la línea base, por lo que la columna nueva no cuenta como alteración. "
          "En la línea base el login se hizo antes de contar; en los demás puntos se contó antes del login, porque cada login agrega una fila en auditoria.", ""]
    extra = []
    for k, t in puntos[3:]:
        c = fotos.get(k)
        if c:
            dif = ["%s: %s a %s" % (tb, base["filas"].get(tb), c["filas"].get(tb)) for tb in tablas if base["filas"].get(tb) != c["filas"].get(tb)]
            extra.append([t, "; ".join(dif) or "iguales a la línea base", "sí" if c["sha256_bd"] == base["sha256_bd"] else "no"])
    if extra:
        L += ["Comprobación adicional después de las caídas:", "", tabla(["Punto", "Cantidades distintas a la línea base", "SHA-256 igual"], extra)]

    # c
    L += ["## c. Actualización, volver atrás, login y descarga", ""]
    r = u.get("respaldo", {})
    filas = [("Inicio de la ventana de actualización", hora(u.get("inicio_ventana"))), ("Respaldo previo (pg_dump formato custom)", "%s, %s bytes, %s, SHA-256 %s" % (r.get("ruta", SIN), r.get("bytes", SIN), hora(r.get("hora")), r.get("sha256", SIN))),
             ("Orden de detener la aplicación", hora(u.get("inicio_sin_servicio"))), ("Construcción de las imágenes (docker-compose build --no-cache)", "%s s; %s pasos marcados CACHED (solo imagen base y directorio de trabajo; las instalaciones npm se ejecutaron)" % (n(u.get("construccion_s")), u.get("construccion_pasos_en_cache", SIN))),
             ("Migración aplicada", hora(u.get("migracion_aplicada"))),
             ("Tiempo sin servicio de la actualización", "%s s (API %s s, WEB %s s)" % (n(u.get("sin_servicio_total_s")), n(u.get("sin_servicio_s", {}).get("API")), n(u.get("sin_servicio_s", {}).get("WEB")))),
             ("Fin de la ventana de actualización", hora(u.get("fin_ventana"))), ("Volumen de PostgreSQL conservado", ("sí (creado %s antes y después)" % u["volumen_antes"]) if u.get("volumen_antes") and u.get("volumen_antes") == u.get("volumen_despues") else SIN if not u else "no"),
             ("Imágenes iguales antes y después de construir", ("sí" if u.get("imagenes_antes") == u.get("imagenes_despues") else "no") if u else SIN),
             ("Inicio de volver atrás", hora(v.get("inicio_ventana"))), ("pg_restore", "%s s" % n(v.get("pg_restore_s"))),
             ("Duración de volver atrás (hasta API y WEB en 200)", "%s s (API %s s, WEB %s s)" % (n(v.get("duracion_s")), n(v.get("sin_servicio_s", {}).get("API")), n(v.get("sin_servicio_s", {}).get("WEB")))),
             ("Fin de volver atrás", hora(v.get("fin_ventana")))]
    L += [tabla(["Dato", "Valor"], filas)]
    accesos = [("Verificación previa (antes de la prueba)", R.get("verificacion_previa"))] + [(t, fotos[k]["acceso"]) for k, t in hay]
    L += [tabla(["Punto", "Hora", "Login HTTP", "Descarga HTTP", "Bytes", "SHA-256 igual al de la línea base"],
                [[t, hora(a.get("hora")), a.get("login_http"), a.get("descarga_http"), a.get("bytes"), "sí" if a.get("sha256") and a.get("sha256") == base.get("acceso", {}).get("sha256") else "no"] for t, a in accesos if a])]

    # d
    L += ["## d. Caídas provocadas", ""]
    L += ["Método: `kill -9` al proceso principal del contenedor, ejecutado desde fuera con un contenedor auxiliar que comparte el espacio de procesos del host de Docker (`--pid=host`). "
          "Se usó porque simula una muerte inesperada del proceso. No se usó `docker stop` ni `docker kill`: Docker los considera detención manual y restart unless-stopped no actúa."]
    demo = R.get("demo_kill")
    if demo:
        L += ["Demostración previa en un contenedor desechable: con `docker kill`, corriendo 10 s después: %s (reinicios: %d); con `kill -9` al proceso, corriendo 10 s después: %s (reinicios: %d)."
              % ("sí" if demo["docker_kill"]["corriendo_10s_despues"] else "no", demo["docker_kill"]["reinicios"], "sí" if demo["kill_proceso"]["corriendo_10s_despues"] else "no", demo["kill_proceso"]["reinicios"])]
    L += [""]
    for clave, titulo in (("caida_api", "Caída de la API (hora 1)"), ("caida_bd", "Caída de la base de datos (hora 2)")):
        d = R.get(clave, {})
        L += ["### " + titulo, ""]
        if "servicios" not in d:
            L += [SIN + ": " + next((e["error"] for e in R.get("errores", []) if e["paso"] in (clave.split("_")[1], "general")), "el paso no se ejecutó"), ""]
            continue
        L += ["Comando: `%s`" % d["comando"], "", "Hora del comando: %s. Contenedor: %s. Recuperación automática: %s. Reinicios contados por Docker: %s."
              % (hora(d["hora"]), d["contenedor"], "sí" if d["automatica"] else "no", ", ".join("%s = %d" % kv for kv in d["reinicios"].items())), ""]
        L += [tabla(["Comprobación (cada 0,25 s)", "Falló", "Primer fallo", "Vuelve a responder", "Segundos desde el comando", "Errores vistos"],
                    [[k, "sí" if s["fallo_observado"] else "no", hora(s["primer_fallo"]) if s["primer_fallo"] else "ninguno", hora(s["vuelve"]) if s["vuelve"] else ("no aplica" if not s["fallo_observado"] else "no volvió"),
                      n(s["segundos_desde_comando"]) if s["segundos_desde_comando"] is not None else ("no aplica" if not s["fallo_observado"] else SIN), ", ".join(s["detalles_de_fallo"]).replace("codigo ", "código de salida ") or "ninguno"] for k, s in d["servicios"].items()])]
        if d.get("manual"):
            L += ["Reinicio manual: `%s` a las %s; segundos hasta responder: %s." % (d["manual"]["comando"], hora(d["manual"]["hora"]), d["manual"].get("segundos")), ""]
        if d.get("eventos_docker"):
            L += ["Eventos de Docker:", "", tabla(["Hora (reloj de Docker)", "Evento", "Contenedor", "Detalle"], [[e["hora"][:23].replace("T", " "), e["accion"], e["contenedor"], "sin código" if "<no value>" in e["detalle"] else e["detalle"]] for e in d["eventos_docker"]])]
    L += ["Los segundos se miden desde que se envió el comando, con el reloj del equipo, e incluyen el arranque del contenedor auxiliar; por eso son una cota superior.", ""]

    # e
    L += ["## e. Disponibilidad por servicio", ""]
    if not est:
        L += [SIN, ""]
    for s in SERVICIOS:
        L += ["### %s (GET %s/)" % (s, "http://localhost:4445" if s == "API" else "http://localhost:3334"), ""]
        if not est:
            continue
        k, p = est["Uptime Kuma"][s], est["Sondeo"][s]

        def fila(nombre, f):
            return [nombre, f(k), f(p)]

        filas = [fila("Chequeos esperados", lambda e: e["esperados"]), fila("Chequeos registrados", lambda e: e["registrados"]),
                 fila("Chequeos fallidos (todos)", lambda e: e["fallidos"]), fila("Chequeos excluidos", lambda e: e["n_excluidos"]),
                 fila("Detalle de exclusiones (chequeos, fallidos)", lambda e: "; ".join("%s: %d, %d" % (m, a, b) for m, (a, b) in e["excluidos"].items()) or "ninguno"),
                 fila("Chequeos considerados", lambda e: e["incluidos"]), fila("Fallidos entre los considerados", lambda e: e["fallidos_incluidos"]),
                 fila("Disponibilidad CON exclusiones (evalúa el criterio 4)", lambda e: n(e["con"], 3) + " %"),
                 fila("Caída equivalente con exclusiones (fallidos x intervalo)", lambda e: n(e["caida_min_con"]) + " min"),
                 fila("Disponibilidad SIN exclusiones, todo incluido (informativa)", lambda e: n(e["sin"], 3) + " %"),
                 fila("Caída equivalente sin exclusiones", lambda e: n(e["caida_min_sin"]) + " min"),
                 fila("Proyección a 30 días con exclusiones (min de caída, referencial)", lambda e: n(None if e["con"] is None else (100 - e["con"]) / 100 * MES_MIN, 1)),
                 fila("Proyección a 30 días sin exclusiones (min de caída, referencial)", lambda e: n(None if e["sin"] is None else (100 - e["sin"]) / 100 * MES_MIN, 1))]
        L += [tabla(["Dato", "Uptime Kuma", "Sondeo independiente"], filas)]
        caidas = [[fu, hora(c["inicio"]), hora(c["fin"]) if c["fin"] else "sin recuperación en la ventana", n(c["duracion"], 1) if c["duracion"] is not None else SIN, c["chequeos"], c["motivo"], c["detalle"][:80]]
                  for fu in est for c in est[fu][s]["caidas"]]
        L += ["Lista de caídas según los chequeos (inicio = primer chequeo fallido, fin = siguiente chequeo correcto):", ""]
        L += [tabla(["Fuente", "Inicio", "Fin", "Duración (s)", "Chequeos fallidos", "Origen", "Detalle"], caidas) if caidas else "Ningún chequeo fallido en ninguna de las dos fuentes.\n"]
        cortes = medidas_directas(R, s)
        total = sum(c[2] for c in cortes)
        L += ["Cortes medidos directamente (muestreo de 0,25 s durante las ventanas y las caídas provocadas):", ""]
        L += [tabla(["Origen", "Inicio", "Duración (s)"], [[a, hora(b), n(c)] for a, b, c in cortes]) if cortes else "No se observaron cortes.\n"]
        if cortes and real:
            a = 100 * (1 - total / real)
            L += ["Suma de esos cortes: %s s. Disponibilidad calculada con ellos sobre la observación completa: %s %% (informativa; solo cubre lo medido en esos momentos). Proyección referencial: %s min en 30 días."
                  % (n(total), n(a, 3), n((100 - a) / 100 * MES_MIN, 1)), ""]
        kd = R.get("monitores", {})
        ruta = os.path.join(carpeta, "kuma_exportacion.json")
        if os.path.exists(ruta) and s in kd:
            m = json.load(open(ruta, encoding="utf8"))["monitores"][s]
            L += ["Porcentaje que muestra el propio Uptime Kuma (incluye todo; clave en horas): %s. Latencia media según Kuma: %s ms." % (
                ", ".join("%s h: %s %%" % (h, n(100 * x, 3)) for h, x in m["disponibilidad_segun_kuma"].items()) or SIN, m["latencia_media_ms"]), ""]
    L += ["Objetivo de referencia: 99,5 % mensual equivale a 216 min de caída como máximo en 30 días (43.200 min). En 3 horas equivale a 0,9 min, menos que un solo chequeo fallido con intervalo de 60 s. "
          "La proyección a 30 días es solo referencial: 3 horas no permiten medir un mes.", ""]

    # f
    L += ["## f. Criterios de aceptación", ""]
    L += [tabla(["Criterio", "Evaluación", "Dato que lo sustenta"], [[a, marca(b), c] for a, b, c in cr]) if cr else SIN + "\n"]

    if est and real:
        partes = []
        for s_ in SERVICIOS:
            total = sum(c[2] for c in medidas_directas(R, s_))
            partes.append("%s: %s %% según Uptime Kuma y %s %% según el sondeo; %s s de cortes medidos cada 0,25 s (%s min)"
                          % (s_, n(est["Uptime Kuma"][s_]["sin"], 3), n(est["Sondeo"][s_]["sin"], 3), n(total), n(total / 60)))
        L += ["**El criterio 4 depende de las exclusiones.** Con todo incluido (informativo): %s. El límite de referencia es 99,5 %% y 0,9 min (54 s) en 3 horas." % ". ".join(partes), ""]

    # g
    L += ["## g. Resultado global, hallazgos y limitaciones", "", "**CP-24: %s**" % glob, "", "### Hallazgos", ""]
    h = hallazgos(R, est, carpeta) if est else []
    L += ["- " + x for x in h] or ["- Sin hallazgos adicionales."]
    if R.get("errores"):
        L += ["", "### Errores durante la ejecución", ""] + ["- %s, paso %s: %s" % (hora(e["hora"]), e["paso"], e["error"][:400]) for e in R["errores"]]
    huecos = [(fu, s, a, b) for fu in est for s in SERVICIOS for a, b in est[fu][s]["huecos"]]
    L += ["", "### Limitaciones", "",
          "- La observación duró 3 horas: no permite afirmar la disponibilidad de un mes.",
          "- Con un chequeo cada 60 s, un corte más corto puede quedar entre dos chequeos y no registrarse. Los cortes provocados se midieron aparte cada 0,25 s.",
          "- La aplicación, Uptime Kuma y el sondeo corrieron en el mismo equipo: no se mide la red ni una caída del equipo completo.",
          "- La nueva versión no cambia el código: solo se agrega la columna y se reconstruyen las imágenes sin caché, con el servicio detenido. La construcción requiere acceso a la red y forma parte del tiempo sin servicio; construir antes de detener lo acortaría (no medido).",
          "- Antes de la prueba se hizo un ensayo corto del guion en el mismo equipo (8 minutos, salida fuera de la evidencia). La prueba parte desde el estado base restaurado y con el historial de Uptime Kuma vacío.",
          "- Los criterios aplicados son los de esta ejecución. El informe original pedía 72 horas, 21,6 min de caída como máximo contando las caídas provocadas, y las caídas en las horas 24 y 48; aquí la observación fue de 3 horas, con las caídas en las horas 1 y 2, y el criterio 4 las excluye.",
          "- La ventana de volver atrás también se excluyó del criterio 4, porque es una detención planificada; los datos con todo incluido aparecen en la sección e.",
          "- Chequeos faltantes (huecos mayores que 1,5 intervalos): %s." % ("; ".join("%s %s entre %s y %s" % (fu, s, hora(a), hora(b)) for fu, s, a, b in huecos) or "ninguno")]
    faltan = ["%s %s: %d de %d" % (fu, s, est[fu][s]["registrados"], est[fu][s]["esperados"]) for fu in est for s in SERVICIOS if est[fu][s]["registrados"] != est[fu][s]["esperados"]]
    if faltan:
        L += ["- Cantidad de chequeos distinta a la esperada: %s." % "; ".join(faltan)]
    kuma = sorted(t for t, s, _, _ in fuentes["Uptime Kuma"] if s == "API")
    if len(kuma) > 1:
        L += ["- Intervalo medio real entre chequeos de Uptime Kuma (API): %s s." % n((kuma[-1] - kuma[0]) / (len(kuma) - 1), 3)]
    desfases = []
    for k, nombre, campo in (("actualizacion", "actualización", "inicio_sin_servicio"), ("volver_atras", "volver atrás", "inicio_sin_servicio"),
                             ("caida_api", "caída de la API", "hora"), ("caida_bd", "caída de la base de datos", "hora")):
        if R.get(k, {}).get(campo) and R.get("inicio_prueba"):
            d = (ep(R[k][campo]) - ep(R["inicio_prueba"])) % R["intervalo_s"]
            desfases.append("%s %s s" % (nombre, n(0.0 if d > R["intervalo_s"] - 0.5 else d, 1)))
    if desfases:
        L += ["- Los pasos se programaron en minutos exactos desde el inicio, igual que los chequeos del sondeo. Segundos entre un chequeo del sondeo y el comienzo de cada corte: %s. Por esa coincidencia el sondeo no podía registrar las caídas provocadas ni el volver atrás, que duraron mucho menos que un intervalo. Las duraciones provienen del muestreo de 0,25 s." % "; ".join(desfases)]
    L += [""]

    # h
    L += ["## h. Tiempos para la Tabla 50", ""]
    auto = ep(R["fin_script"]) - ep(R["inicio_script"]) if R.get("fin_script") else None

    def lapso(a, b):
        return ep(b) - ep(a) if a and b else None

    partes = [("Preparación (restaurar, Uptime Kuma, demostración de método)", lapso(R.get("inicio_script"), R.get("inicio_prueba"))),
              ("Actualización (ventana)", lapso(u.get("inicio_ventana"), u.get("fin_ventana"))),
              ("Volver atrás (ventana)", lapso(v.get("inicio_ventana"), v.get("fin_ventana"))),
              ("Caída de la API (hasta recuperar)", lapso(R.get("caida_api", {}).get("hora"), R.get("caida_api", {}).get("fin"))),
              ("Caída de la base de datos (hasta recuperar)", lapso(R.get("caida_bd", {}).get("hora"), R.get("caida_bd", {}).get("fin"))),
              ("Exportación, capturas y cierre", lapso(R.get("fin_prueba"), R.get("fin_script")))]
    L += [tabla(["Medición real de la ejecución automatizada", "Duración", "Segundos"], [["**Tiempo total (de inicio a fin del guion)**", dur(auto), n(auto, 1)], ["Observación continua", dur(real), n(real, 1)]] + [[a, dur(b), n(b, 1)] for a, b in partes])]
    activo = sum(x[1] for x in ESTIMACION_MANUAL)
    fuera = sum(x[1] for x in ESTIMACION_MANUAL if not x[2])
    L += ["**ESTIMACIÓN del tiempo manual (no medida).** Supone una persona que ya conoce el sistema y los comandos, sin errores ni repeticiones:", "",
          tabla(["Actividad manual", "Minutos estimados", "Dentro de las 3 h de observación"], [[a, b, "sí" if c else "no"] for a, b, c in ESTIMACION_MANUAL]),
          "Trabajo activo estimado: %d min. Duración total estimada: %d min (180 min de observación más %d min de actividades antes y después)." % (activo, 180 + fuera, fuera), "",
          "Tiempo manual: no medido. La cifra anterior es solo una estimación para la columna de comparación.", ""]
    L += ["## Archivos de evidencia", "", "- Carpeta `resultados/cp24/`: `sondeo.py`, `migracion.sql`, `sondeo.csv`, `kuma_heartbeat.csv`, `kuma_exportacion.json`, `resultados_cp24.json`, `muestras_*.csv`, `logs/`, `respaldo_cp24_previo.dump`%s." %
          ("".join(", `%s`" % c for c in R.get("capturas", []))),
          "- Registro del caso: `resultados/evidencia/CP-24.txt`.",
          "- Reproducción: `resultados/cp24.py` (usa `resultados/cp24_informe.py` para los cálculos y este informe).",
          "- Parte automática: ambiente, estado base, Uptime Kuma, sondeo, línea base, actualización, comparaciones, volver atrás, caídas, exportación, capturas, cálculos e informe.",
          "- Parte manual: abrir Docker, instalar uptime-kuma-api, revisar capturas e informe y registrar el resultado en casos.json.", ""]
    if R.get("capturas_error"):
        L += ["Capturas de Uptime Kuma: no se pudieron generar (%s)." % R["capturas_error"], ""]
    texto = "\n".join(L).replace("\u2014", ",").replace("\u2013", ",")
    with open(os.path.join(carpeta, "INFORME_CP24.md"), "w", encoding="utf8", newline="\n") as f:
        f.write(texto)
    with open(os.path.join(carpeta, "calculos_cp24.json"), "w", encoding="utf8") as f:
        json.dump({"resultado": glob, "criterios": [{"criterio": a, "evaluacion": marca(b), "dato": c} for a, b, c in cr], "estadisticas": est, "hallazgos": h}, f, ensure_ascii=False, indent=1)
    print("Informe generado:", os.path.join(carpeta, "INFORME_CP24.md"), "|", glob)
