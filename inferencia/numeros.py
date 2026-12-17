"""Números y años escritos en letras, con tolerancia a errores del OCR ('DES MIF VENTICINGO' -> 2025)."""
import re

from catalogos.numeros import NUMEROS
from inferencia.difuso import distancia, palabra_conocida


def numero_en_palabras(texto):
    """'VEINTIUNO' -> 21, 'TREINTA Y UNO' -> 31, 'DOS MIL TRECE' -> 2013, '15' -> 15."""
    texto = re.sub(r"[^A-Z0-9 ]", " ", texto).strip()
    if re.fullmatch(r"\d{1,4}", texto):
        return int(texto)
    total, parcial = 0, 0
    for palabra in texto.split():
        if palabra == "Y":
            continue
        if palabra == "MIL":
            total += (parcial or 1) * 1000
            parcial = 0
            continue
        valor = palabra_conocida(palabra, NUMEROS)
        if valor is None:
            return None
        parcial += valor
    return total + parcial if (total or parcial) else None


def _anios_en_letras():
    """Formas de años admitidos, sin espacios: también reconoce 'DosmilVeinticuatro'."""
    unidades = {v: k for k, v in NUMEROS.items() if 1 <= v <= 29}
    unidades.update({1: "UNO", 21: "VEINTIUNO"})
    decenas = {v: k for k, v in NUMEROS.items() if 30 <= v <= 90 and v % 10 == 0}
    formas = {}
    for anio in range(1950, 2101):
        resto = anio % 100
        prefijo = "MILNOVECIENTOS" if anio < 2000 else "DOSMIL"
        if anio == 2100:
            formas["DOSMILCIEN"] = anio
            continue
        if resto == 0:
            sufijo = ""
        elif resto < 30:
            sufijo = unidades[resto]
        else:
            sufijo = decenas[(resto // 10) * 10]
            if resto % 10:
                sufijo += "Y" + unidades[resto % 10]
        formas[prefijo + sufijo] = anio
    return formas


ANIOS_EN_LETRAS = _anios_en_letras()


def _sufijos_parecidos(prefijo, resto, distancias):
    """Anota en distancias los años de esa base cuyo resto ('VEINTICINCO') se parece a resto."""
    if len(resto) < 4:
        return
    tolerancia = max(1, len(resto) // 3)
    for forma, anio in ANIOS_EN_LETRAS.items():
        if forma.startswith(prefijo) and len(forma) > len(prefijo):
            d = distancia(resto, forma[len(prefijo):], tolerancia)
            if d <= tolerancia and d < distancias.get(anio, 99):
                distancias[anio] = d


def _anio_por_partes(compacto, palabras=()):
    """'DESMILLENTICUATRE' -> {2024}. La base ('DOS MIL') admite 1 letra de error y el resto
    una por cada 3 letras; solo vale el año más cercano si no empata con otro.
    Con las palabras separadas, la base admite 1 letra por palabra: 'DES MIF VENTICINGO' -> {2025}."""
    distancias = {}
    for prefijo in ("DOSMIL", "MILNOVECIENTOS"):
        for corte in range(len(prefijo) - 1, len(prefijo) + 2):
            if distancia(compacto[:corte], prefijo, 1) <= 1:
                _sufijos_parecidos(prefijo, compacto[corte:], distancias)
    for base in (("DOS", "MIL"), ("MIL", "NOVECIENTOS")):
        if len(palabras) > len(base) and all(
                distancia(p, b, 1) <= 1 for p, b in zip(palabras, base)):
            _sufijos_parecidos("".join(base), "".join(palabras[len(base):]), distancias)
    if not distancias:
        return set()
    minimo = min(distancias.values())
    mejores = {anio for anio, d in distancias.items() if d == minimo}
    return mejores if len(mejores) == 1 else set()


def leer_anio_ocr(texto):
    """(año, aproximado, palabras usadas). Lee el inicio de una frase; no incluye firmas ni texto posterior."""
    sin_relleno = re.sub(r"\.{2,}|[·…_]+", " ", texto)
    palabras = re.findall(r"[A-Z0-9]+", re.split(r"[,;:.]", sin_relleno)[0])[:32]
    if palabras and palabras[-1] == "Y":
        return None, False, []
    candidatos = []
    for cantidad in range(1, len(palabras) + 1):
        compacto = "".join(palabras[:cantidad])
        if compacto.isdigit():
            if cantidad == 1 and len(compacto) == 4 and 1950 <= int(compacto) <= 2100:
                candidatos.append((cantidad, int(compacto), False))
            continue
        if compacto in ANIOS_EN_LETRAS:
            candidatos.append((cantidad, ANIOS_EN_LETRAS[compacto], False))
        elif len(compacto) >= 8:
            if any(forma.startswith(compacto) for forma in ANIOS_EN_LETRAS):
                continue  # 'VEINTI' es un fragmento, no una corrección segura de 'VEINTE'.
            # Solo una corrección de letra y un único año posible. Nunca adivina entre empates.
            posibles = {anio for forma, anio in ANIOS_EN_LETRAS.items()
                        if distancia(compacto, forma, 1) <= 1}
            if len(posibles) != 1 and len(compacto) >= 12:
                posibles = _anio_por_partes(compacto, palabras[:cantidad])
            if len(posibles) == 1:
                candidatos.append((cantidad, posibles.pop(), True))
    if not candidatos:
        return None, False, []
    # Un prefijo 'DOS MIL' no debe imponerse sobre 'DOS MIL VEINTICUATRO'.
    cantidad, anio, aproximado = max(candidatos, key=lambda c: (c[0], not c[2]))
    if cantidad < len(palabras):
        siguiente = palabras[cantidad]
        # No convertir 'dos mil veinti...' en 2000 ni un año truncado en una fecha segura.
        if (siguiente.isdigit() or siguiente in NUMEROS or siguiente in {"MIL", "Y", "CIEN"}
                or siguiente.startswith(("VEINT", "TREINT", "CUARENT", "CINCUENT", "SESENT", "SETENT", "OCHENT", "NOVENT"))
                or (len(siguiente) >= 6 and any(len(k) >= 6 and distancia(siguiente, k, 2) <= 2 for k in NUMEROS))
                or palabra_conocida(siguiente, NUMEROS) is not None):  # 'DOS MIL TRESE' no es 2000
            return None, False, []
    return anio, aproximado, palabras[:cantidad]
