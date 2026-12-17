"""Certificado de nacimiento (SERECI).

El formulario R-62 escribe cada dato sobre una línea con su rótulo debajo o delante («<< NOMBRE >>» y debajo
«NOMBRES Y APELLIDOS DEL INSCRITO»). El OCR entrega por bloques primero los datos y después los rótulos, así que
se lee por secciones (entre rótulos fijos del formulario) y cada valor se valida por su forma: día, mes, año,
departamento. Si el texto no tiene la estructura del R-62, se usa la lectura por rótulos de siempre.
"""
import re
from datetime import date

from catalogos.lugares import DEPARTAMENTOS
from catalogos.numeros import MESES
from inferencia import Inferencia, valor
from inferencia.difuso import elegir_unico
from inferencia.fechas import extraer_fecha
from inferencia.lugares import departamento_en_texto, lugar_por_partes
from inferencia.texto import normalizar
from lectores.comun import campo, corregir_rotulos, fecha_rotulada, persona

# Rótulos impresos del R-62: no son datos. Una línea puede traer el rótulo y el dato juntos ('FOLIO NO. 181').
_ROTULOS_R62 = re.compile(
    r"^(?:CERTIFICO QUE EN LA OFICIALIA(?: NO\.?)?|LIBRO NO\.?|PARTIDA NO\.?|FOLIO NO\.?|DEL DEPARTAMENTO|"
    r"DEPARTAMENTO|PROVINCIA|LOCALIDAD|CON FECHA DE PARTIDA:?(?: DIA)?|DIA|MES|ANO|HORA|SEXO:?|"
    r"FECHA DE NACIMIENTO:?|LUGAR DE NACIMIENTO:?|NOMBRES Y APELLIDOS (?:DEL INSCRITO|DE LA INSCRITA|DEL PADRE|"
    r"DE LA MADRE)|SE HALLA INSCRITO EL NACIMIENTO DE:?|SE HALLA INSCRITA EL NACIMIENTO DE:?|NOTA ACLARATORIA:?|"
    r"LUGAR Y FECHA|DE EMISION)\s*")
_NOMBRE = re.compile(r"<<\s*([A-Z][A-Z .'-]+?)\s*>>")
_ES_R62 = re.compile(r"NOMBRES Y APELLIDOS DEL INSCRIT|CON FECHA DE PARTIDA|FORM\.? R-62")
_DEPARTAMENTOS = {d.replace(" ", ""): d for d in DEPARTAMENTOS}


def _valores(lineas):
    """Datos de un tramo: sin rótulos del formulario; si el rótulo y el dato vienen juntos, queda el dato."""
    datos = []
    for linea in lineas:
        resto = linea
        while True:
            m = _ROTULOS_R62.match(resto)
            if not m or not m.group(0):
                break
            resto = resto[m.end():]
        resto = resto.strip(" .:")
        if resto:
            datos.append(resto)
    return datos


def _tramo(lineas, desde, hasta):
    """Líneas entre la primera que empieza con `desde` y la siguiente que empieza con `hasta` (sin incluirlas)."""
    inicio = next((i for i, l in enumerate(lineas) if re.match(desde, l)), None)
    if inicio is None:
        return []
    fin = next((i for i in range(inicio + 1, len(lineas)) if re.match(hasta, lineas[i])), len(lineas))
    return lineas[inicio + 1:fin]


def _mes(texto):
    """'SEPTIEMBRE' -> (9, False); 'FEBRER0' -> (2, True); si no es un mes, (None, False)."""
    leido = texto.replace(" ", "")
    if leido in MESES:
        return MESES[leido], False
    elegido, _ = elegir_unico(leido, MESES) if leido.isalpha() and len(leido) >= 4 else (None, None)
    return (MESES[elegido], True) if elegido else (None, False)


def _fecha_en_valores(datos):
    """Primer día, mes y año seguidos ('11', 'FEBRERO', '2002'), tolerando un dato suelto entre ellos."""
    for i, dia in enumerate(datos):
        if not re.fullmatch(r"\d{1,2}", dia):
            continue
        for j in range(i + 1, min(i + 3, len(datos))):
            mes, corregido = _mes(datos[j])
            if not mes:
                continue
            for k in range(j + 1, min(j + 3, len(datos))):
                if re.fullmatch(r"(?:19|20)\d{2}", datos[k]):
                    try:
                        f = date(int(datos[k]), mes, int(dia))
                    except ValueError:
                        break
                    leido = "%s DE %s DE %s" % (dia, datos[j], datos[k])
                    if corregido:
                        return Inferencia(f.strftime("%d/%m/%Y"), literal=leido, corregido=True,
                                          interpretacion="%s · %s = %02d · %s" % (dia, datos[j], mes, datos[k]),
                                          nota="Mes leído con corrección de OCR; verificar")
                    return Inferencia(f.strftime("%d/%m/%Y"), literal=leido)
            break
    return Inferencia("")


def _es_departamento(texto):
    elegido, _ = elegir_unico(texto.replace(" ", ""), _DEPARTAMENTOS)
    return _DEPARTAMENTOS.get(texto.replace(" ", "")) or (_DEPARTAMENTOS[elegido] if elegido else "")


def _lugar(datos, fuente):
    """Departamento, provincia y localidad a partir del primer dato que es un departamento.
    Provincia y localidad son los datos siguientes con letras; un número ('10') ya es otra cosa."""
    for i, dato in enumerate(datos):
        if _es_departamento(dato):
            partes = [dato]
            for siguiente in datos[i + 1:i + 3]:
                if re.search(r"\d", siguiente) or _mes(siguiente)[0]:
                    break
                partes.append(siguiente)
            return i, lugar_por_partes("-".join(partes), fuente)
    return None, {}


def _nombres(lineas):
    """{'INSCRITO': ..., 'PADRE': ..., 'MADRE': ...} por el rótulo que sigue a cada «<< nombre >>»."""
    hallados, sin_rotulo = {}, []
    for i, linea in enumerate(lineas):
        m = _NOMBRE.search(linea)
        if not m:
            continue
        siguiente = " ".join(lineas[i + 1:i + 3])
        quien = re.search(r"NOMBRES Y APELLIDOS (?:DEL |DE LA )?(INSCRIT|PADRE|MADRE)", siguiente)
        nombre = re.sub(r"\s+", " ", m.group(1)).strip()
        if quien:
            hallados.setdefault({"INSCRIT": "INSCRITO"}.get(quien.group(1), quien.group(1)), nombre)
        else:
            sin_rotulo.append(nombre)
    for quien, nombre in zip(["INSCRITO", "PADRE", "MADRE"], sin_rotulo):  # sin rótulos: el orden del formulario
        hallados.setdefault(quien, nombre)
    return hallados


def _apellidos(inscrito, padre, madre):
    """Nombres y apellidos del inscrito por los de sus padres: 'LUIS ALBERTO MORALES VILLACA' con padre
    '... MORALES FRANCO' y madre '... VILLACA SANCHEZ' -> paterno MORALES, materno VILLACA, nombres LUIS ALBERTO.
    Solo si las dos últimas palabras aparecen en el nombre del padre y de la madre; si no, no se separa."""
    palabras = inscrito.split()
    if len(palabras) < 3 or not padre or not madre:
        return {}
    paterno, materno = palabras[-2], palabras[-1]
    if paterno not in padre.split() or materno not in madre.split():
        return {}
    explicacion = "%s = paterno (del padre) · %s = materno (de la madre)" % (paterno, materno)
    fuente = "apellidos del padre y de la madre"
    return {"nombres": " ".join(palabras[:-2]),
            "apellido_paterno": Inferencia(paterno, literal=inscrito, interpretacion=explicacion, fuente=fuente),
            "apellido_materno": Inferencia(materno, fuente=fuente),
            "apellidos": "%s %s" % (paterno, materno)}


def _fecha_de_nacimiento(datos):
    """En cifras ('11 FEBRERO 2002') y en letras ('ONCE DE FEBRERO DE DOS MIL DOS'): si coinciden, se explica
    con la de letras; si no, vale la de cifras y se avisa."""
    cifras = _fecha_en_valores(datos)
    letras = Inferencia("")
    for dato in datos:
        if re.search(r"[A-Z]{3,} DE [A-Z]{4,} DE [A-Z]", dato):
            letras, _ = extraer_fecha(dato)
            if letras:
                break
    if cifras and letras and cifras.valor != letras.valor:
        return Inferencia(cifras.valor, literal=letras.literal, interpretacion=letras.interpretacion, corregido=True,
                          fuente="fecha en cifras", nota="En letras dice %s; verificar" % letras.valor)
    if letras:
        letras.fuente = "fecha en cifras y en letras" if cifras else "fecha en letras"
        return letras
    return cifras


def _formulario_r62(t):
    lineas = t.splitlines()
    campos = {}
    # Registro: oficialía, libro, partida, folio, departamento, provincia, localidad y fecha de partida.
    registro = _valores(_tramo(lineas, r"CERTIFICADO DE NACIMIENTO", r"SE HALLA INSCRIT"))
    i_lugar, lugar = _lugar(registro, "oficialía del registro")
    numeros = registro[:i_lugar] if i_lugar is not None else []
    numeros = [n for n in numeros if re.search(r"\d", n)]
    if len(numeros) == 4:  # Solo si están los cuatro: con uno de menos no se sabe cuál falta.
        campos.update(dict(zip(["oficialia", "libro", "partida", "folio"], numeros)))
    if lugar:
        campos["departamento"] = lugar["departamento"]
        campos["provincia"] = lugar.get("provincia", "")
        campos["localidad"] = lugar.get("localidad", "")
    campos["fecha_inscripcion"] = _fecha_en_valores(registro[i_lugar or 0:])
    # Inscrito, padre y madre.
    nombres = _nombres(lineas)
    campos["nombre_persona"] = nombres.get("INSCRITO", "")
    campos["nombre_padre"] = nombres.get("PADRE", "")
    campos["nombre_madre"] = nombres.get("MADRE", "")
    campos.update(_apellidos(campos["nombre_persona"], campos["nombre_padre"], campos["nombre_madre"]))
    # Lugar de nacimiento.
    _, nacido = _lugar(_valores(_tramo(lineas, r"SE HALLA INSCRIT", r"NACIONALIDAD")), "lugar de nacimiento")
    if nacido:
        partes = [nacido["departamento"].valor, nacido.get("provincia", ""), nacido.get("localidad", "")]
        campos["lugar_nacimiento"] = nacido.get("lugar") or " - ".join(p for p in partes if p)
        campos["departamento_nacimiento"] = nacido["departamento"]
        campos["provincia_nacimiento"] = nacido.get("provincia", "")
        campos["localidad_nacimiento"] = nacido.get("localidad", "")
    # Fecha de nacimiento y sexo: entre la nacionalidad y el nombre del padre.
    nacimiento = _valores(_tramo(lineas, r"NACIONALIDAD", r".*<<"))
    campos["fecha_nacimiento"] = _fecha_de_nacimiento(nacimiento)
    sexo = next((d for d in nacimiento if d in ("MASCULINO", "FEMENINO")), "")
    campos["sexo"] = sexo
    # Lugar y fecha de emisión (al pie): sin los códigos de verificación ('E5YAK1KE').
    emision = [d for d in _valores(_tramo(lineas, r"LUGAR Y FECHA", r"$^"))[:12]
               if not (re.search(r"\d", d) and re.search(r"[A-Z]", d))]
    campos["fecha_emision"] = _fecha_en_valores(emision)
    lugar_emision = next((d for d in emision if d.isalpha() and not _mes(d)[0]), "")
    campos["lugar_emision"] = lugar_emision if departamento_en_texto(lugar_emision, "") else ""
    return campos


def extraer_nacimiento(texto):
    t = corregir_rotulos(normalizar_nacimiento(texto))
    campos = persona(t)
    campos.update({"fecha_nacimiento": fecha_rotulada(t, r"FECHA DE NACIMIENTO|NACIDO EL|NACIDA EL"),
                   "lugar_nacimiento": campo(t, r"LUGAR DE NACIMIENTO"),
                   "departamento": campo(t, r"DEPARTAMENTO"), "provincia": campo(t, r"PROVINCIA"),
                   "localidad": campo(t, r"LOCALIDAD|MUNICIPIO"),
                   "nacionalidad": campo(t, r"NACIONALIDAD"), "sexo": campo(t, r"SEXO"),
                   "nombre_padre": campo(t, r"NOMBRE DEL PADRE|NOMBRES Y APELLIDOS DEL PADRE|PADRE"),
                   "nombre_madre": campo(t, r"NOMBRE DE LA MADRE|NOMBRES Y APELLIDOS DE LA MADRE|MADRE"),
                   "oficialia": campo(t, r"OFICIALIA(?: DE REGISTRO CIVIL)?"),
                   "libro": campo(t, r"LIBRO"), "partida": campo(t, r"PARTIDA"), "folio": campo(t, r"FOLIO"),
                   "fecha_inscripcion": fecha_rotulada(t, r"FECHA DE INSCRIPCION|FECHA DE REGISTRO"),
                   "fecha_emision": fecha_rotulada(t, r"FECHA DE EMISION|FECHA DE EXPEDICION")})
    if _ES_R62.search(t):
        # En el R-62 los rótulos no tienen el dato al lado: lo leído por rótulos se descarta.
        r62 = _formulario_r62(t)
        for clave in list(campos):
            if clave != "nacionalidad":
                campos[clave] = ""
        campos.update({clave: dato for clave, dato in r62.items() if valor(dato)})
        for clave in ("departamento_nacimiento", "provincia_nacimiento", "localidad_nacimiento", "lugar_emision"):
            campos.setdefault(clave, "")
        return campos
    # El departamento rotulado se corrige contra el catálogo; si no coincide con ninguno, queda como se leyó.
    departamento = departamento_en_texto(campos["departamento"], "rótulo DEPARTAMENTO")
    if departamento:
        campos["departamento"] = departamento
    return campos



def normalizar_nacimiento(texto):
    """Como normalizar(), que borra '>' (restos de markdown), pero conserva '<<' y '>>': en el R-62 encierran
    los nombres."""
    return normalizar((texto or "").replace("<<", "\u00ab").replace(">>", "\u00bb")).replace("\u00ab", "<<").replace("\u00bb", ">>")
