"""Normalización del texto del OCR: mayúsculas, sin tildes y espacios limpios."""
import re
import unicodedata


def plano(texto):
    """Mayúsculas y sin tildes; conserva saltos de línea y signos."""
    t = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in t if unicodedata.category(c) != "Mn").upper()


def normalizar(texto):
    """Mayúsculas, sin tildes, sin markdown y espacios colapsados por línea."""
    t = plano(texto)
    t = re.sub(r"<!--.*?-->", " ", t)          # marcadores de imagen de Docling (antes de quitar '>')
    t = re.sub(r"[#*_`|>]+", " ", t)           # restos del markdown de Docling
    lineas = [re.sub(r"[ \t]+", " ", l).strip() for l in t.splitlines()]
    return "\n".join(l for l in lineas if l)


def antes_en_linea(t, pos):
    """Texto de la misma línea antes de pos (máx. 40 caracteres)."""
    return t[max(t.rfind("\n", 0, pos) + 1, pos - 40):pos]


def espacios(texto):
    """Colapsa espacios, saltos de línea y rellenos de puntos ('29 . DIAS … DEL')."""
    return re.sub(r"[\s.·…_]+", " ", texto).strip()
