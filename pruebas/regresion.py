"""Regresión de la extracción: guarda lo que devuelve cada ruta para una lista de documentos y lo compara después.

El OCR de cada página queda en caché (--cache), así que tras cambiar extractores o catálogos la comparación
no vuelve a leer las imágenes: tarda segundos. Los documentos y las salidas son datos personales: la lista,
la caché y las salidas van fuera del repositorio (o en resultados/, que está en .gitignore).

Uso:
    python pruebas/regresion.py guardar  --muestras lista.txt --cache DIR --salida DIR [--codigo CARPETA]
    python pruebas/regresion.py comparar --muestras lista.txt --cache DIR --salida DIR --base DIR_ANTERIOR

lista.txt: una ruta por línea (PDF o imagen); las líneas con # se ignoran.
--codigo: carpeta de Tilcayo a importar (por defecto, la de este repositorio).
"""
import argparse
import hashlib
import json
import os
import pickle
import sys
from concurrent.futures import Future

RUTAS = ("auto", "titulo", "carnet", "certificado-nacimiento")


class PoolConCache:
    """Sustituye al pool de procesos: corre motor.procesar en este proceso y guarda cada página en disco."""

    def __init__(self, carpeta):
        self.carpeta = carpeta
        os.makedirs(carpeta, exist_ok=True)

    def submit(self, funcion, trabajo):
        tipo, datos = trabajo[0], trabajo[1]
        indice = trabajo[2] if len(trabajo) > 2 else None
        modo = trabajo[3] if len(trabajo) > 3 else "completo"
        clave = hashlib.sha1(datos).hexdigest() + "-%s-%s-%s" % (tipo, indice, modo)
        ruta = os.path.join(self.carpeta, clave + ".pkl")
        futuro = Future()
        if os.path.exists(ruta):
            with open(ruta, "rb") as archivo:
                futuro.set_result(pickle.load(archivo))
            return futuro
        resultado = funcion(trabajo)
        with open(ruta, "wb") as archivo:
            pickle.dump(resultado, archivo)
        futuro.set_result(resultado)
        return futuro


def _cargar_tilcayo(codigo, cache):
    sys.path.insert(0, codigo)
    import servicio
    import motor
    motor.iniciar()
    modulo = sys.modules.get("lectura") or servicio  # el pool vive en lectura.py (antes en servicio.py)
    modulo.POOL = PoolConCache(cache)
    return servicio


def _leer_todo(servicio, ruta):
    datos = open(ruta, "rb").read()
    nombre = "documento" + os.path.splitext(ruta)[1].lower()
    salida = {}
    for r in RUTAS:
        try:
            salida[r] = servicio.LECTORES["/ocr/" + r](nombre, datos)
        except Exception as error:  # se registra como resultado: también es una diferencia
            salida[r] = {"error": "%s: %s" % (type(error).__name__, error)}
    return json.loads(json.dumps(salida, ensure_ascii=False, default=str))


def _archivo(salida, ruta):
    return os.path.join(salida, hashlib.sha1(ruta.encode()).hexdigest()[:16] + ".json")


def _diferencias(antes, ahora, camino=""):
    if isinstance(antes, dict) and isinstance(ahora, dict):
        for clave in sorted(set(antes) | set(ahora)):
            if clave not in ahora:
                yield "%s.%s: quitado" % (camino, clave)
            elif clave not in antes:
                yield "%s.%s: nuevo = %s" % (camino, clave, json.dumps(ahora[clave], ensure_ascii=False)[:120])
            else:
                yield from _diferencias(antes[clave], ahora[clave], camino + "." + clave)
    elif antes != ahora:
        yield "%s: %s -> %s" % (camino, json.dumps(antes, ensure_ascii=False)[:120], json.dumps(ahora, ensure_ascii=False)[:120])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("accion", choices=("guardar", "comparar"))
    parser.add_argument("--muestras", required=True)
    parser.add_argument("--cache", required=True)
    parser.add_argument("--salida", required=True)
    parser.add_argument("--base")
    parser.add_argument("--codigo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    args = parser.parse_args()
    rutas = [l.strip() for l in open(args.muestras, encoding="utf-8") if l.strip() and not l.startswith("#")]
    servicio = _cargar_tilcayo(args.codigo, args.cache)
    os.makedirs(args.salida, exist_ok=True)
    distintos = 0
    for i, ruta in enumerate(rutas, 1):
        resultado = {"ruta": ruta, "rutas": _leer_todo(servicio, ruta)}
        with open(_archivo(args.salida, ruta), "w", encoding="utf-8") as archivo:
            json.dump(resultado, archivo, ensure_ascii=False, indent=1)
        if args.accion == "guardar":
            auto = resultado["rutas"]["auto"]
            print("%3d/%d %-60s %s · %s" % (i, len(rutas), os.path.basename(ruta)[:60], auto.get("categoria"), auto.get("documento")), flush=True)
            continue
        base = os.path.join(args.base, os.path.basename(_archivo(args.salida, ruta)))
        if not os.path.exists(base):
            print("SIN BASE  %s" % ruta)
            continue
        cambios = list(_diferencias(json.load(open(base, encoding="utf-8"))["rutas"], resultado["rutas"]))
        if cambios:
            distintos += 1
            print("DISTINTO  %s" % os.path.basename(ruta))
            for cambio in cambios[:40]:
                print("    " + cambio)
    if args.accion == "comparar":
        print("%d de %d documentos con diferencias" % (distintos, len(rutas)))


if __name__ == "__main__":
    main()
