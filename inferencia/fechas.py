"""Fechas: numéricas, con el mes en letras o enteramente en letras ('a los veintinueve días del mes de julio
del año dos mil veinticinco'). Devuelven una Inferencia con lo escrito y cómo se leyó cada parte."""
import re
from datetime import date

from catalogos.numeros import MESES, NUMEROS
from inferencia import Inferencia
from inferencia.difuso import distancia
from inferencia.numeros import leer_anio_ocr, numero_en_palabras
from inferencia.texto import antes_en_linea, espacios

MES_RE = "|".join(MESES)


def armar_fecha(d, mes, a):
    try:
        d, a = int(d), int(a)
        if 1 <= d <= 31 and 1 <= mes <= 12 and 1950 <= a <= 2100:
            date(a, mes, d)  # descarta 31 de abril, 29 de febrero no bisiesto, etc.
            return "%02d/%02d/%04d" % (d, mes, a)
    except (TypeError, ValueError):
        pass
    return ""


def es_fecha_descartable(t, pos):
    """Fecha de nacimiento o de una ley/resolución citada en el texto."""
    previo = antes_en_linea(t, pos)
    fin = t.find("\n", pos)
    linea = t[t.rfind("\n", 0, pos) + 1:fin if fin >= 0 else len(t)]
    if re.search(r"PROMULGAD|RESOLUCI|CONSTITUCI|DECRETO|\bLEY\b", linea):  # 'CREADA POR LEY 2115 DEL 5 DE ...'
        return True
    # «Plurinacional» forma parte de la fórmula de expedición de muchos diplomas.
    # Buscar palabras de nacimiento completas evita descartar esa fecha por «NACI».
    nacimiento = r"\b(?:NACID[OA]S?|NACIMIENTO|NACIO)\b"
    if re.search(nacimiento, previo):
        return True
    # 'Nacido el ...' dos líneas arriba y la fecha sola en su línea (sin 'Lugar, ')
    lugar_coma = re.search(r"[A-Z]+\s*,\s*$", previo)
    return bool(not lugar_coma and re.search(nacimiento, t[max(0, pos - 100):pos]))


def _explicar(dia_txt, dia, mes_txt, mes, anio_txt, anio):
    """'VEINTINUEVE = 29 · JULIO = 07 · DES MIF VENTICINGO = 2025'; los números escritos en cifras quedan solos.
    Si el día y el año ya están en cifras ('5 DE ABRIL DE 2013') no hay nada que explicar: devuelve ''."""
    dia_txt, anio_txt = dia_txt.strip(), anio_txt.strip()
    if dia_txt.isdigit() and anio_txt.isdigit():
        return ""
    return " · ".join([dia_txt if dia_txt.isdigit() else "%s = %d" % (dia_txt, dia),
                       "%s = %02d" % (mes_txt, mes),
                       anio_txt if anio_txt.isdigit() else "%s = %d" % (anio_txt, anio)])  # '20 24 = 2024'


def _fechas_manuscritas(t):
    """Fechas mixtas, cortas o solemnes, con año en letras y saltos de línea del OCR: (posición, Inferencia)."""
    dias = r"\d{1,2}|[A-Z]{2,15}(?:\s+Y\s+[A-Z]{2,8})?"
    # Las líneas para completar el diploma dejan puntos entre los datos y los rótulos:
    # «Diecinueve . días del mes.de Marzo de dos mil ... Veintiuno».
    separador = r"[\s.·…_]+"
    patron = (r"\b(" + dias + r")" + separador +
              # 'días del mes de Marzo' o, sin el 'de', 'días del mes Marzo' (UAP 2009)
              r"(?:DIAS?" + separador + r"DEL" + separador + r"MES" + separador + r"(?:DE" + separador + r")?|DE" + separador + r")" +
              r"([A-Z]{4,12})" + separador + r"(?:[A-Z]" + separador + r")?DE(?:L)?" + separador +  # 'DICIEMBRE D DEL'
              r"(?:ANO" + separador + r")?([A-Z0-9][A-Z0-9\s.·…_]{0,100})")
    # Lookahead permite evaluar otras fechas aunque el fragmento del año las abarque.
    for m in re.finditer(r"(?=(" + patron + r"))", t):
        if re.search(r"\bY[\s.·…_]*$", antes_en_linea(t, m.start())):
            continue  # No interpretar 'un' de 'treinta y un' como otra fecha posterior.
        dia_txt, mes_txt, anio_txt = m.group(2, 3, 4)
        dia = numero_en_palabras(dia_txt)
        mes = MESES.get(mes_txt)
        if mes is None:
            # 2 letras de error en meses largos ('OCTULIRE' -> OCTUBRE), si el mes es único.
            tolerancia_mes = 2 if len(mes_txt) >= 7 else 1
            posibles = {valor for palabra, valor in MESES.items()
                        if distancia(mes_txt, palabra, tolerancia_mes) <= tolerancia_mes}
            mes = posibles.pop() if len(posibles) == 1 else None
        anio, aproximado, usadas = leer_anio_ocr(anio_txt)
        f = armar_fecha(dia, mes, anio)
        if f and not es_fecha_descartable(t, m.start()):
            corregido = bool(aproximado or mes_txt not in MESES or (
                not dia_txt.isdigit() and any(p not in NUMEROS and p != "Y" for p in dia_txt.split())))
            anio_escrito = " ".join(usadas)
            yield m.start(), Inferencia(
                f, literal=espacios(t[m.start(2):m.start(4)] + anio_escrito),
                interpretacion=_explicar(dia_txt, dia, mes_txt, mes, anio_escrito, anio), corregido=corregido,
                nota="Fecha interpretada con corrección de OCR; verificar" if corregido else "")


def _fecha_literal_en_bloques(t):
    """Encabezados sueltos que Docling ordena como mes/base del año, rótulo, día y año."""
    separador = r"[\s.·…_]+"
    patron = (r"\b(" + MES_RE + r")" + separador + r"DE(?:L)?" + separador +
              r"(DOS\s*MIL|MIL\s*NOVECIENTOS)" + separador +
              r"DIAS?" + separador + r"DEL" + separador + r"MES" + separador + r"DE" + separador +
              r"([A-Z]{2,15}(?:[ \t]+Y[ \t]+[A-Z]{2,8})?)[ \t.·…_]*\n" +
              r"[\s.·…_]*([A-Z][A-Z \t]{1,60})(?=\n|$)")
    fechas = set()
    for m in re.finditer(patron, t):
        previo = t[max(0, m.start() - 200):m.start()]
        # Solo reconstruir dentro de una fórmula explícita de expedición.
        if not re.search(r"\bES\s+DADO\s+EN\b[\s\S]*\bA\s+LOS[\s.·…_]*$", previo):
            continue
        if es_fecha_descartable(t, m.start()):
            continue
        mes, base_anio, dia, sufijo_anio = m.groups()
        anio, _, _ = leer_anio_ocr(base_anio + " " + sufijo_anio)
        fecha = armar_fecha(numero_en_palabras(dia), MESES[mes], anio)
        if fecha:
            fechas.add(fecha)
    return fechas.pop() if len(fechas) == 1 else ""


def _fechas_emision_en_columnas(t):
    """Relaciona los campos rotulados de expedición cuando el OCR altera las columnas: (posición, Inferencia)."""
    marcas = list(re.finditer(r"\b(?:EMITID[OA]\s*EN|EXPEDID[OA]\s*EN|ES\s+DADO\s+EN)\b", t))
    separador = r"[\s.·…_\-–—]*"
    patron_dia = r"\bA\s*LOS" + separador + r"(\d{1,2}(?!\d)|[A-Z]{2,15}(?:\s+Y\s+[A-Z]{2,8})?)\b"
    patron_anio = r"\bDE(?:L)?" + separador + r"(?:ANO" + separador + r")?([12]\d{3})\b"
    for i, marca in enumerate(marcas):
        previo = antes_en_linea(t, marca.start())
        if re.search(r"RESOLUCI|DECRETO|\bLEY\b|\bNACID[OA]\b|NACIMIENTO", previo):
            continue
        fin = min(marca.start() + 350, marcas[i + 1].start() if i + 1 < len(marcas) else len(t))
        bloque = re.split(r"\b(?:RECTOR|VICERRECTOR|SECRETARIO|FIRMA|REGISTRAD[OA])\b", t[marca.start():fin])[0]
        if re.search(r"\bNACID[OA]S?\b|NACIMIENTO|RESOLUCI|DECRETO", bloque):
            continue
        if not re.search(r"\bDIAS?" + separador + r"DEL" + separador + r"MES" + separador + r"DE", bloque):
            continue
        dias = list(re.finditer(patron_dia, bloque))
        meses = list(re.finditer(r"\b(" + MES_RE + r")\b", bloque))
        anios = list(re.finditer(patron_anio, bloque))
        valores_dia = {numero_en_palabras(m.group(1)) for m in dias}
        valores_mes = {MESES[m.group(1)] for m in meses}
        valores_anio = {int(m.group(1)) for m in anios}
        if len(valores_dia) != 1 or len(valores_mes) != 1 or len(valores_anio) != 1:
            continue
        dia, mes, anio = valores_dia.pop(), valores_mes.pop(), valores_anio.pop()
        fecha = armar_fecha(dia, mes, anio)
        if fecha:
            reordenada = not (dias[0].start() < meses[0].start() < anios[0].start())
            # Literal: desde 'A LOS' (o el primero de los tres) hasta el año, como quedó en el OCR.
            desde = min(dias[0].start(), meses[0].start(), anios[0].start())
            hasta = max(dias[0].end(), meses[0].end(), anios[0].end())
            yield marca.start(), Inferencia(
                fecha, literal=espacios(bloque[desde:hasta]),
                interpretacion=_explicar(dias[0].group(1), dia, meses[0].group(1), mes, anios[0].group(1), anio),
                corregido=reordenada,
                nota="Fecha reconstruida a partir de campos separados del OCR; verificar" if reordenada else "")


def extraer_fecha(cuerpo, legalizacion=""):
    """(Inferencia de la fecha de emisión dd/mm/aaaa, Inferencia de mes y año si falta el día).
    Prefiere la de expedición."""
    t = re.sub(r"(?<=\d)(?=DIAS?\b)", " ", cuerpo)  # 'A LOS 29DIAS DEL MES'
    candidatas = []  # (prioridad, posición, Inferencia)
    patrones = [
        # 'A LOS: 26 DIAS DEL MES NOVIEMBRE DE 20 24', '14 DIASDEL MES' (OCR pega o parte palabras)
        (3, r"A\s+LOS\s*:?\s*(\d{1,2})\s*DIAS?\s*DEL\s+MES\s+(?:DE\s+)?(%s)\s+DE(?:L|L\s+ANO)?\s+(\d{2}\s?\d{2})\b" % MES_RE),
        (2, r"(\d{1,2})\s*DE\s+(%s)\s+DE(?:L)?\s+(\d{4})" % MES_RE),
    ]
    for prio, patron in patrones:
        for m in re.finditer(patron, t):
            mes = MESES[m.group(2)]
            f = armar_fecha(m.group(1), mes, m.group(3).replace(" ", ""))
            if f and not es_fecha_descartable(t, m.start()):
                previo = antes_en_linea(t, m.start())
                p = prio + (1 if re.search(r"[A-Z]+\s*,\s*$", previo) else 0)
                candidatas.append((p, m.start(), Inferencia(
                    f, literal=espacios(m.group(0)),
                    interpretacion=_explicar(m.group(1), int(m.group(1)), m.group(2), mes, m.group(3),
                                             int(m.group(3).replace(" ", ""))))))
    for m in re.finditer(r"\b(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})\b", t):
        f = armar_fecha(m.group(1), int(m.group(2)), m.group(3))
        if f and not es_fecha_descartable(t, m.start()):
            candidatas.append((1, m.start(), Inferencia(f, literal=m.group(0))))
    for posicion, inferencia in _fechas_manuscritas(t):
        previo = antes_en_linea(t, posicion)
        prioridad = 3 if re.search(r"A\s+LOS[\s.·…_]*$", previo) else 2
        prioridad += 1 if re.search(r"[A-Z]+\s*,\s*$", previo) else 0
        candidatas.append((prioridad, posicion, inferencia))
    for posicion, inferencia in _fechas_emision_en_columnas(t):
        candidatas.append((4, posicion, inferencia))
    if candidatas:
        # Mayor prioridad; ante empate, la que aparece más abajo (pie del documento)
        candidatas.sort(key=lambda c: (c[0], c[1]))
        return candidatas[-1][2], ""

    fecha_en_bloques = _fecha_literal_en_bloques(t)
    if fecha_en_bloques:
        return Inferencia(fecha_en_bloques, corregido=True,
                          nota="Fecha reconstruida a partir del orden del OCR; verificar"), ""

    # La legalización de la USFX trae la fecha de registro del título original
    m = re.search(r"REGISTRAD[OA].{0,60}?EN\s+FECHA\s+(\d{1,2})\s*DE\s+(%s)\s+DE(?:L)?\s+(\d{4})" % MES_RE,
                  legalizacion, re.S)
    if m:
        f = armar_fecha(m.group(1), MESES[m.group(2)], m.group(3))
        if f:
            return Inferencia(f, literal=espacios(m.group(0)), fuente="registro del título en la legalización",
                              nota="Es la fecha de registro del título, no la de emisión; verificar"), ""

    # Sin día legible ('a los de abril de 2010'): se informa mes y año para que el
    # usuario complete el día, pero no se inventa una fecha.
    for m in re.finditer(r"\b(%s)\s+DE(?:L)?\s+(\d{4})\b" % MES_RE, t):
        if 1950 <= int(m.group(2)) <= 2100 and not es_fecha_descartable(t, m.start()):
            return Inferencia(""), Inferencia("%s de %s" % (m.group(1).capitalize(), m.group(2)), literal=m.group(0),
                                              nota="No se leyó el día; complételo")
    return Inferencia(""), ""


def fecha_de_valor(valor):
    """Fecha de un valor rotulado ('28 DE JUNIO DE 2023', '02/09/1983', '1983-09-02') -> Inferencia."""
    patrones = [
        (r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b", "dmy"),
        (r"\b(\d{4})-(\d{2})-(\d{2})\b", "ymd"),
        (r"\b(\d{1,2})\s+DE\s+(" + MES_RE + r")\s+DE(?:L)?\s+(\d{4})\b", "letras"),
    ]
    # Carnet antiguo con el mes deformado ('24 e Noyembre de 2031').
    letras = re.search(r"\b(\d{1,2})\s*D?E\s+([A-Z]{4,10})\s+DE(?:L)?\s+(\d{4})\b", valor)
    if letras and letras.group(2) not in MESES:
        tolerancia = 2 if len(letras.group(2)) >= 7 else 1
        posibles = {v for k, v in MESES.items() if distancia(letras.group(2), k, tolerancia) <= tolerancia}
        if len(posibles) == 1:
            mes = posibles.pop()
            try:
                f = date(int(letras.group(3)), mes, int(letras.group(1))).strftime("%d/%m/%Y")
                return Inferencia(f, literal=letras.group(0), corregido=True,
                                  interpretacion="%s · %s = %02d · %s" % (letras.group(1), letras.group(2), mes, letras.group(3)),
                                  nota="Mes leído con corrección de OCR; verificar")
            except ValueError:
                pass
    for patron, formato in patrones:
        m = re.search(patron, valor)
        if not m:
            continue
        try:
            a, b, c = m.groups()
            if formato == "ymd":
                f = date(int(a), int(b), int(c))
            else:
                f = date(int(c), MESES[b] if formato == "letras" else int(b), int(a))
            if 1850 <= f.year <= 2100:
                return Inferencia(f.strftime("%d/%m/%Y"), literal=m.group(0) if formato == "letras" else "")
        except (ValueError, KeyError):
            pass
    return Inferencia("")
