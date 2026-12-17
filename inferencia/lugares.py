"""Lugares: departamento a partir de una sigla ('PD'), de una ciudad ('Cobija') o del nombre del departamento,
y país de la nacionalidad. Tolera errores del OCR sin adivinar entre empates."""
import re

from catalogos.lugares import DEPARTAMENTOS, PAISES
from inferencia import Inferencia
from inferencia.difuso import elegir_unico
from inferencia.texto import espacios, plano

_POR_SIGLA = {sigla: depto for depto, datos in DEPARTAMENTOS.items() for sigla in datos["siglas"]}

# Lugar compacto ('SANTACRUZ') -> (lugar, departamento), agrupado por cantidad de palabras.
_LUGARES = {}
for _depto, _datos in DEPARTAMENTOS.items():
    for _lugar in [_depto] + _datos["ciudades"]:
        _LUGARES.setdefault(len(_lugar.split()), {})[_lugar.replace(" ", "")] = (_lugar, _depto)


def departamento_por_sigla(sigla, fuente="sigla"):
    """'PD' -> Inferencia('PANDO'). Solo siglas exactas: con dos letras no hay margen para corregir."""
    depto = _POR_SIGLA.get((sigla or "").strip().upper())
    if not depto:
        return Inferencia("")
    return Inferencia(depto, literal=sigla, interpretacion="%s = %s" % (sigla, depto), fuente=fuente)


def departamento_en_texto(texto, fuente):
    """Departamento mencionado en un fragmento ('EN COBIJA PANDP' -> PANDO), por su nombre o el de una ciudad.

    Prueba primero los lugares de más palabras ('SANTA CRUZ' antes que 'CRUZ'). Con errores de OCR admite
    1 letra en nombres de 5 a 7 letras y 2 en los más largos, si ningún otro lugar empata."""
    palabras = re.findall(r"[A-Z]+", plano(texto))
    todos = {compacto: dato for opciones in _LUGARES.values() for compacto, dato in opciones.items()}
    usadas, hallados = set(), []  # (posición, leído, lugar, departamento, corregido)

    def anotar(i, n, compacto, corregido):
        lugar, depto = todos[compacto]
        hallados.append((i, " ".join(palabras[i:i + n]), lugar, depto, corregido))
        usadas.update(range(i, i + n))

    # 1) Coincidencias exactas, aunque el OCR pegue las palabras ('ELALTO', 'SANTACRUZ').
    for n in (3, 2, 1):
        for i in range(len(palabras) - n + 1):
            leido = "".join(palabras[i:i + n])
            if not usadas & set(range(i, i + n)) and leido in todos:
                anotar(i, n, leido, False)
    # 2) Con errores de OCR, solo entre lugares de la misma cantidad de palabras y sin empates.
    for n in sorted(_LUGARES, reverse=True):
        for i in range(len(palabras) - n + 1):
            leido = "".join(palabras[i:i + n])
            if usadas & set(range(i, i + n)) or len(leido) < 5 or palabras[i] in ("DE", "LA", "EN", "Y"):
                continue
            elegido, _ = elegir_unico(leido, _LUGARES[n])
            if elegido:
                anotar(i, n, elegido, True)
    if not hallados:
        return Inferencia("")
    hallados.sort()
    depto = hallados[0][3]
    otros = sorted({h[3] for h in hallados} - {depto})
    # 'COBIJA = PANDO' · 'PANDP = PANDO' · 'CHAPARE = COCHABAMBA'
    partes = []
    for _, leido, lugar, d, _ in hallados:
        nombre = lugar if lugar == d else "%s (%s)" % (lugar, d) if leido != lugar else d
        partes.append("%s = %s" % (leido, nombre) if leido != nombre else leido)
    corregido = any(h[4] for h in hallados)
    nota = ""
    if otros:
        nota = "También menciona %s; verificar" % ", ".join(otros)
    elif corregido:
        nota = "Lugar leído con corrección de OCR; verificar"
    return Inferencia(depto, literal=espacios(texto), interpretacion=" · ".join(partes), corregido=corregido or bool(otros),
                      fuente=fuente, nota=nota)


def lugar_por_partes(texto, fuente="lugar de nacimiento"):
    """'COCHABAMBA-AYOPAYA-COCAPATA' -> {lugar, departamento, provincia, localidad}.

    El carnet escribe el lugar como departamento-provincia-localidad. Si la primera parte es un departamento
    (con tolerancia de OCR), las demás se toman por su orden; si no (un país, un lugar sin guiones), solo se
    busca el departamento en todo el texto."""
    leido = (texto or "").strip()
    partes = [p.strip(" .,") for p in re.split(r"\s*-\s*", leido) if p.strip(" .,")]
    if len(partes) < 2:
        return {"departamento": departamento_en_texto(leido, fuente) if leido else Inferencia("")}
    primera = departamento_en_texto(partes[0], fuente)
    if not primera or len(partes) > 3:
        return {"departamento": departamento_en_texto(leido, fuente)}
    nombres = ["departamento", "provincia", "localidad"]
    lectura = ["%s = %s" % (partes[0] if partes[0] == primera.valor else "%s (%s)" % (partes[0], primera.valor), "departamento")]
    lectura += ["%s = %s" % (parte, nombre) for parte, nombre in zip(partes[1:], nombres[1:])]
    resultado = {"departamento": Inferencia(primera.valor, fuente=fuente)}
    if primera.corregido:  # Sin corrección, el lugar ya se ve separado en sus tres campos: no hay que explicarlo.
        resultado["lugar"] = Inferencia(leido, literal=leido, interpretacion=" · ".join(lectura), corregido=True,
                                        fuente="orden del carnet: departamento - provincia - localidad",
                                        nota=primera.nota)
    for parte, nombre in zip(partes[1:], nombres[1:]):
        resultado[nombre] = parte
    return resultado


def pais_cercano(valor):
    """Nacionalidad corregida al país más parecido (1 letra; 2 en nombres largos) si no empata con otro.
    Si no se parece a ninguno, queda como se leyó."""
    leido = plano(valor).strip()
    if not leido or leido in PAISES:
        return valor
    pais, _ = elegir_unico(leido, PAISES)
    if not pais:
        return valor
    return Inferencia(pais, literal=valor, interpretacion="%s = %s" % (valor, pais), corregido=True,
                      fuente="lista de países", nota="se leyó %s; se corrigió a %s" % (valor, pais))
