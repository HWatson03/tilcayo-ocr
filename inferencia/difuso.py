"""Comparación tolerante a errores del OCR. Una sola regla para todo Tilcayo: nunca adivinar entre empates."""


def distancia(a, b, maximo=2):
    """Distancia de edición (Levenshtein) acotada: devuelve maximo+1 si la supera."""
    if abs(len(a) - len(b)) > maximo:
        return maximo + 1
    previa = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        actual = [i]
        for j, cb in enumerate(b, 1):
            actual.append(min(previa[j] + 1, actual[j - 1] + 1, previa[j - 1] + (ca != cb)))
        if min(actual) > maximo:
            return maximo + 1
        previa = actual
    return previa[-1]


def palabras_parecidas(a, b):
    """Iguales, o con errores de OCR: 1 letra en palabras de 5+, 2 en palabras de 8+."""
    if a == b:
        return True
    corta = min(len(a), len(b))
    if corta < 5:
        return False
    tolerancia = 2 if corta >= 8 else 1
    return distancia(a, b, tolerancia) <= tolerancia


def palabra_conocida(palabra, diccionario):
    """Valor de la palabra en el diccionario, tolerando errores de OCR ('EINCO' -> CINCO)."""
    if palabra in diccionario:
        return diccionario[palabra]
    if len(palabra) >= 4:
        for clave, valor in diccionario.items():
            if len(clave) >= 4 and distancia(palabra, clave, 1) <= 1:
                return valor
    return None


def tolerancia_por_largo(texto):
    """Letras de error admitidas: 1 hasta 7 letras, 2 en palabras más largas."""
    return 1 if len(texto) <= 7 else 2


def elegir_unico(leido, opciones, tolerancia=None):
    """La opción más parecida a `leido` si está a `tolerancia` letras o menos y ninguna otra empata con ella.

    Devuelve (opción, distancia) o (None, None). Con tolerancia None se usa tolerancia_por_largo."""
    if not leido:
        return None, None
    if leido in opciones:
        return leido, 0
    maximo = tolerancia_por_largo(leido) if tolerancia is None else tolerancia
    cercanos = sorted((distancia(leido, o, maximo + 1), o) for o in opciones)
    if cercanos and cercanos[0][0] <= maximo and (len(cercanos) < 2 or cercanos[1][0] > cercanos[0][0]):
        return cercanos[0][1], cercanos[0][0]
    return None, None
