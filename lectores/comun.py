"""Lectura de campos identificados por rótulos (carnet, certificado de nacimiento). Vacío significa no
legible, nunca inventado."""
import re

from inferencia.difuso import distancia
from inferencia.fechas import fecha_de_valor
from inferencia.texto import normalizar


# Límite entre campos, incluso si Docling los coloca en una misma línea de Markdown.
ROTULOS = (r"NOMBRES(?: Y APELLIDOS)?|APELLIDOS?|APELLIDO PATERNO|APELLIDO MATERNO|"
           r"PRIMER APELLIDO|SEGUNDO APELLIDO|FECHA DE NACIMIENTO|FECHA DE EMISION|"
           r"FECHA DE VENCIMIENTO|FECHA DE EXPIRACION|OCUPACION|PROFESION|GRUPO SANGUINEO|SECCION|"
           r"NUMERO DE CEDULA|DIRECCION|TIPO DE PERMANENCIA|FECHA DE INSCRIPCION|FECHA DE REGISTRO|FECHA DE EXPEDICION|VALIDO HASTA|LUGAR DE NACIMIENTO|NACIONALIDAD|"
           r"DOMICILIO|ESTADO CIVIL|SEXO|PADRE|MADRE|NOMBRE DEL PADRE|NOMBRE DE LA MADRE|"
           r"OFICIALIA|LIBRO|PARTIDA|FOLIO|DEPARTAMENTO|PROVINCIA|LOCALIDAD|MUNICIPIO")


def campo(t, rotulo):
    # Hasta 160 caracteres; una línea de continuación permite rótulos encima del valor.
    for m in re.finditer(r"(?:^|\n|\s)(?:" + rotulo + r")\s*[:.\-]?\s*([^\n]{1,160})", t):
        valor = re.split(r"\b(?:" + ROTULOS + r")\s*:", m.group(1))[0].strip(" .:-")
        if valor and not re.fullmatch(ROTULOS + r"\s*:?", valor):
            return valor
    return ""


# Rótulos que el OCR deforma al inicio de un renglón ('DAMICILIO S/N...'): se corrigen antes de leer los campos.
# Solo rótulos de 7 letras o más y con 1 letra de error, para no tocar nombres ni valores.
_ROTULOS_TOLERADOS = ["DOMICILIO", "DIRECCION", "PROFESION", "OCUPACION", "ESTADO CIVIL", "NACIONALIDAD",
                      "LUGAR DE NACIMIENTO", "FECHA DE NACIMIENTO", "FECHA DE EMISION", "FECHA DE VENCIMIENTO",
                      "APELLIDOS", "OFICIALIA", "DEPARTAMENTO", "PROVINCIA", "LOCALIDAD"]


def corregir_rotulos(t):
    """Corrige el rótulo con el que empieza cada renglón si difiere en una letra de uno conocido."""
    lineas = t.split("\n")
    for i, linea in enumerate(lineas):
        palabras = linea.split(" ")
        for rotulo in _ROTULOS_TOLERADOS:
            n = len(rotulo.split())
            if len(palabras) < n:
                continue
            leido = "".join(palabras[:n])
            compacto = rotulo.replace(" ", "")
            # 'APELLIDO' no es 'APELLIDOS' mal leído ni 'PROVINCIAL' es 'PROVINCIA': no se corrige un prefijo.
            if leido == compacto or not leido.isalpha() or leido.startswith(compacto) or compacto.startswith(leido):
                continue
            if distancia(leido, compacto, 1) <= 1:
                lineas[i] = " ".join([rotulo] + palabras[n:])
                break
    return "\n".join(lineas)


def fecha_rotulada(t, rotulo):
    """Inferencia de la fecha que sigue a un rótulo ('EMITIDA EL 28 DE JUNIO DE 2023')."""
    return fecha_de_valor(campo(t, rotulo))


def persona(t):
    nombres = campo(t, r"NOMBRES(?! Y APELLIDOS| DEL PADRE| DE LA MADRE)(?: DEL INSCRITO| DE LA INSCRITA)?")
    paterno = campo(t, r"APELLIDO PATERNO|PRIMER APELLIDO")
    materno = campo(t, r"APELLIDO MATERNO|SEGUNDO APELLIDO")
    apellidos = campo(t, r"(?<!Y )APELLIDOS(?! DEL PADRE| DE LA MADRE)")
    completo = campo(t, r"NOMBRES Y APELLIDOS(?! DEL PADRE| DE LA MADRE)(?: DEL INSCRITO| DE LA INSCRITA)?")
    return {"nombres": nombres, "apellido_paterno": paterno, "apellido_materno": materno,
            "apellidos": apellidos or " ".join(x for x in [paterno, materno] if x),
            "nombre_persona": completo or " ".join(x for x in [nombres, (" ".join(x for x in [paterno, materno] if x) or apellidos)] if x)}


def sin_pendientes(advertencias, pendientes):
    advertencias[:] = [a for a in advertencias if not a.startswith("No se pudieron leer")]
    if pendientes:
        advertencias.append("No se pudieron leer: " + ", ".join(pendientes) + ".")


def resultado_documento(tipo, texto, extractor):
    campos = extractor(texto)
    claves = {"carnet": ["ci", "nombre_persona", "fecha_nacimiento"],
              "certificado-nacimiento": ["nombre_persona", "fecha_nacimiento", "oficialia", "libro", "partida"]}[tipo]
    pendientes = [clave for clave in claves if not campos.get(clave)]
    advertencias = ["Revise los campos detectados antes de guardar."]
    marcas = {"carnet": r"CEDULA|CARNET|SEGIP|\bC\.?\s*I\.?\b",
              "certificado-nacimiento": r"CERTIFICADO DE NACIMIENTO|SERECI|REGISTRO CIVIL"}
    if not re.search(marcas[tipo], normalizar(texto)):
        advertencias.append("No se reconoció el encabezado del tipo de documento solicitado; confirme que corresponde al archivo.")
    if pendientes:
        advertencias.append("No se pudieron leer: " + ", ".join(pendientes) + ".")
    return {"ok": True, "tipo_documento": tipo, "texto": texto, "campos": campos,
            "campos_pendientes": pendientes, "advertencias": advertencias}
