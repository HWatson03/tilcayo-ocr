"""Envía documentos a un servicio OCR (Tilcayo u OcrDocling) en paralelo y muestra tiempos y campos.

Uso: python pruebas/medir.py [--url http://127.0.0.1:8766] [--cola] tipo:archivo [tipo:archivo ...]
     tipo = titulo | carnet | certificado-nacimiento
--cola los envía uno tras otro (para comparar con el envío en paralelo).
Los archivos son datos personales: no se guardan ni se suben a ningún lado.
"""
import json
import os
import sys
import threading
import time
import urllib.parse
import urllib.request


def enviar(url, tipo, ruta):
    datos = open(ruta, "rb").read()
    pedido = urllib.request.Request("%s/ocr/%s?nombre=%s" % (url, tipo, urllib.parse.quote(os.path.basename(ruta))), datos,
                                    {"Content-Type": "application/octet-stream"})
    inicio = time.time()
    respuesta = json.load(urllib.request.urlopen(pedido, timeout=300))
    return time.time() - inicio, respuesta


def main(argumentos):
    url, cola, documentos = "http://127.0.0.1:8766", False, []
    while argumentos:
        a = argumentos.pop(0)
        if a == "--url":
            url = argumentos.pop(0)
        elif a == "--cola":
            cola = True
        else:
            documentos.append(a.split(":", 1))
    resultados = [None] * len(documentos)

    def uno(i):
        resultados[i] = enviar(url, *documentos[i])

    inicio = time.time()
    if cola:
        for i in range(len(documentos)):
            uno(i)
    else:
        hilos = [threading.Thread(target=uno, args=(i,)) for i in range(len(documentos))]
        [h.start() for h in hilos]
        [h.join() for h in hilos]
    total = time.time() - inicio
    for (tipo, ruta), (segundos, r) in zip(documentos, resultados):
        print("=" * 70)
        print("%s %s: %.2f s | pendientes %s | mrz %s | ia %s" % (tipo, os.path.basename(ruta), segundos, r.get("campos_pendientes"),
                                                                (r.get("mrz") or {}).get("valida"), r.get("campos_ia")))
        print(json.dumps({k: v for k, v in r.get("campos", {}).items() if v}, ensure_ascii=False))
        for a in r.get("advertencias", [])[1:]:
            print("  !", a)
    print("=" * 70)
    print("TOTAL %s: %.2f s" % ("en cola" if cola else "en paralelo", total))


if __name__ == "__main__":
    main(sys.argv[1:])
