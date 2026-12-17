"""Institución que emite el título: nombre oficial de la universidad aunque el OCR lo deforme."""
import re

from catalogos.instituciones import UNIVERSIDADES
from inferencia import Inferencia
from inferencia.difuso import palabras_parecidas
from inferencia.texto import plano


CENTRO_RE = re.compile(r"\b(UNI[VB]ERS[A-Z]{0,2}DAD|INSTITUTO|ESCUELA|NORMAL|ACADEMIA)\b([A-Z ,\.]{3,100})")


# Palabras que terminan el nombre de la institución dentro de una frase
CORTE_CENTRO_RE = re.compile(
    r"\b(?:POR|QUE|HACE|Y\s+DEBIDAMENTE|Y\s+EN|CON|CERTIFICA|REFRENDADO|EN\s+EJERCICIO|DE\s+LA\s+U)\b")


def universidad_conocida(texto):
    """Nombre oficial de la universidad más parecida al texto, o '' si ninguna se parece."""
    palabras = [p for p in re.findall(r"[A-Z]+", texto) if p not in ("DE", "DEL", "LA", "EL", "Y")]
    if len(palabras) < 2:
        return ""
    mejor, mejor_puntaje = "", 0.0
    for nombre in UNIVERSIDADES:
        oficiales = [p for p in nombre.split() if p not in ("DE", "DEL", "LA", "EL", "Y")]
        usadas, coincidencias = set(), 0
        for p in palabras:
            for i, o in enumerate(oficiales):
                if i not in usadas and palabras_parecidas(p, o):
                    usadas.add(i)
                    coincidencias += 1
                    break
        puntaje = 2.0 * coincidencias / (len(palabras) + len(oficiales))
        if puntaje > mejor_puntaje:
            mejor, mejor_puntaje = nombre, puntaje
    return mejor if mejor_puntaje >= 0.75 else ""


def _candidatos_centro(texto):
    res = []
    limpio = re.sub(r"[ \t]*[\"“”«»][ \t]*", " ", texto)
    for m in CENTRO_RE.finditer(limpio):
        resto = CORTE_CENTRO_RE.split(m.group(2))[0]
        # Cortar antes de quitar las comas: 'MAYOR, REAL Y PONTIFICIA' no debe partirse
        resto = re.split(r"\s{2,}|;|\n", resto)[0].replace(",", " ")
        resto = re.sub(r"\s+", " ", resto).strip(" .")
        if re.search(r"[A-Z]{3,}", resto):
            res.append(("UNIVERSIDAD" if m.group(1).startswith("UNI") else m.group(1)) + " " + resto)
    return res


def _corregida(cand, conocida):
    """Inferencia de la universidad, con lo leído si el OCR lo deformó."""
    leido = re.sub(r"\s+", " ", cand).strip()
    if leido == conocida:
        return Inferencia(conocida, fuente="lista de universidades")
    # Solo es corrección si cambian letras: tildes y espacios pegados ('UNIVERSIDADAMAZONICA') no cuentan.
    corregido = plano(leido).replace(" ", "") != conocida.replace(" ", "")
    return Inferencia(conocida, literal=leido, interpretacion="%s = %s" % (leido, conocida), corregido=corregido,
                      fuente="lista de universidades",
                      nota="Universidad leída con corrección de OCR; verificar" if corregido else "")


def departamento_de_universidad(nombre):
    """Departamento de una universidad de sede única, o ''."""
    return (UNIVERSIDADES.get(nombre) or {}).get("departamento", "")


def extraer_centro(cuerpo, todo):
    """Inferencia con el nombre oficial de la institución que emite el título."""
    # Primero, el nombre partido en dos renglones cuando el primero es corto.
    unido = re.sub(r"(?:^|\n)(UNI[VB]ERS[A-Z]{0,2}DAD(?: [A-Z]+)?)\n", lambda m: "\n" + m.group(1) + " ", cuerpo)
    if unido != cuerpo:
        for cand in _candidatos_centro(re.sub(r"[\"“”]", " ", unido)):
            conocida = universidad_conocida(cand)
            if conocida:
                return _corregida(cand, conocida)
    # Primero el cuerpo; luego todo (la USFX repite su nombre completo en la legalización)
    for texto in (cuerpo, todo):
        for cand in _candidatos_centro(texto):
            conocida = universidad_conocida(cand)
            if conocida:
                return _corregida(cand, conocida)
    # Sigla en cualquier parte (sellos de la legalización: 'U.M.S.A.')
    for nombre, datos in UNIVERSIDADES.items():
        for sigla in datos["siglas"]:
            m = re.search(r"\b" + r"\.?\s?".join(sigla) + r"\b\.?", todo)
            if m:
                return Inferencia(nombre, literal=m.group(0), interpretacion="%s = %s" % (m.group(0), nombre),
                                  fuente="sigla de la universidad")
    # Institución no listada: la primera con al menos tres palabras propias
    for cand in _candidatos_centro(cuerpo):
        if len(re.findall(r"[A-Z]{3,}", cand)) >= 3:
            return Inferencia(re.sub(r"\s+", " ", cand), fuente="institución fuera de la lista")
    return Inferencia("")
