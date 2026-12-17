"""Respaldo con Gemini solo para los campos que el OCR local no pudo leer.

Apagado mientras no exista TILCAYO_GEMINI_KEY. Al encenderlo, el documento sale del servidor hacia
Google: con un proyecto en la cuota gratuita, Google puede usar ese contenido para entrenar.

Por cada modelo de TILCAYO_GEMINI_MODELOS hace como mucho 2 intentos (503 = saturado). Con 429 (cuota
agotada) pasa directo al siguiente modelo. Nunca lanza: si falla, devuelve ({}, "").
"""
import base64
import json
import logging
import os
import time
import urllib.error
import urllib.request

CLAVE = os.environ.get("TILCAYO_GEMINI_KEY", "")
MODELOS = [m.strip() for m in os.environ.get("TILCAYO_GEMINI_MODELOS", "gemini-3.5-flash-lite,gemini-3.1-flash-lite").split(",")
           if m.strip()]
TIEMPO_LIMITE = float(os.environ.get("TILCAYO_GEMINI_TIEMPO", "30"))
URL = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"

log = logging.getLogger("tilcayo")


def activo():
    return bool(CLAVE)


def completar(datos, mime, documento, faltantes):
    """(valores leídos para las claves faltantes, modelo que respondió)."""
    if not CLAVE or not faltantes:
        return {}, ""
    instruccion = ("Documento: %s de Bolivia. Devuelve solo JSON con exactamente estas claves: %s. "
                   "Fechas en DD/MM/AAAA. Copia el texto tal como está impreso. Deja \"\" lo que no se vea; "
                   "nunca inventes ni deduzcas datos." % (documento, ", ".join(faltantes)))
    cuerpo = json.dumps({
        "contents": [{"parts": [{"inline_data": {"mime_type": mime, "data": base64.b64encode(datos).decode()}},
                                {"text": instruccion}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
    }).encode()
    for modelo in MODELOS:
        for intento in range(2):
            pedido = urllib.request.Request(URL % modelo, cuerpo, {"Content-Type": "application/json", "x-goog-api-key": CLAVE})
            try:
                respuesta = json.load(urllib.request.urlopen(pedido, timeout=TIEMPO_LIMITE))
                partes = respuesta["candidates"][0]["content"]["parts"]
                valores = json.loads("".join(p.get("text", "") for p in partes if not p.get("thought")))
                if isinstance(valores, list):
                    valores = valores[0] if valores else {}
                leidos = {k: str(v).strip() for k, v in valores.items() if k in faltantes and v is not None and str(v).strip()}
                return leidos, respuesta.get("modelVersion", modelo)
            except urllib.error.HTTPError as error:
                log.warning("Gemini %s respondió %s", modelo, error.code)
                if error.code != 503:
                    break
                time.sleep(1.5 * (intento + 1))
            except Exception as error:  # red caída, JSON inválido, respuesta sin candidatos
                log.warning("Gemini %s falló: %s", modelo, type(error).__name__)
                break
    return {}, ""
