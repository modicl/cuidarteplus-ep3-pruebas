"""CP-24: sondeo independiente de disponibilidad (respaldo y cruce de los datos de Uptime Kuma).

Uso: python sondeo.py --salida sondeo.csv [--inicio EPOCH] [--intervalo 60] [--duracion 10800]

Hace GET a la API y a la WEB en instantes fijos (inicio + n * intervalo) y escribe un CSV con:
  marca_de_tiempo  ISO 8601 con zona horaria, tomada al enviar la solicitud
  servicio         API o WEB
  codigo_http      codigo recibido; 0 significa que no hubo respuesta
  latencia_ms      milisegundos hasta la respuesta o hasta el error
Si el equipo se suspende, los chequeos perdidos no se recuperan ni se inventan: quedan como huecos.
"""
import argparse, csv, datetime, math, threading, time
import requests

SERVICIOS = {"API": "http://localhost:4445/", "WEB": "http://localhost:3334/"}
TIEMPO_MAXIMO = 10  # segundos por solicitud


def sondear(sesion, url):
    t0 = time.perf_counter()
    try:
        codigo = sesion.get(url, timeout=TIEMPO_MAXIMO).status_code
    except requests.RequestException:
        codigo = 0
    return codigo, round((time.perf_counter() - t0) * 1000, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", required=True)
    ap.add_argument("--inicio", type=float, default=None)
    ap.add_argument("--intervalo", type=float, default=60)
    ap.add_argument("--duracion", type=float, default=10800)
    a = ap.parse_args()
    inicio = a.inicio or time.time()
    total = int(math.ceil(a.duracion / a.intervalo))
    candado = threading.Lock()
    with open(a.salida, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["marca_de_tiempo", "servicio", "codigo_http", "latencia_ms"])
        f.flush()

        def ciclo(nombre, url):
            sesion = requests.Session()
            sesion.trust_env = False
            for i in range(total):
                objetivo = inicio + i * a.intervalo
                while time.time() < objetivo:
                    time.sleep(max(0.0, min(1.0, objetivo - time.time())))
                if time.time() - objetivo >= a.intervalo:
                    continue  # chequeo perdido (equipo suspendido o bloqueado)
                marca = datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")
                sesion.close()  # conexion nueva en cada chequeo
                codigo, ms = sondear(sesion, url)
                with candado:
                    w.writerow([marca, nombre, codigo, ms])
                    f.flush()

        hilos = [threading.Thread(target=ciclo, args=s) for s in SERVICIOS.items()]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
    print("sondeo terminado", datetime.datetime.now().astimezone().isoformat(timespec="seconds"))


if __name__ == "__main__":
    main()
