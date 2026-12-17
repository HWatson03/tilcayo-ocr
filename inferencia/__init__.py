"""Inferencias: cada dato que Tilcayo deduce, con lo que dice el documento y cómo se leyó.

Un extractor devuelve un dict campo -> valor. El valor puede ser un texto simple o una `Inferencia` cuando
hay algo que explicar: lo escrito en el documento (`literal`), cómo se convirtió (`interpretacion`), de dónde
salió (`fuente`) y si hubo que corregir errores del OCR (`corregido`, `nota`). Así un campo nuevo se suma
como texto y pasa a `Inferencia` cuando lo necesita, sin tocar a los demás.
"""
from dataclasses import asdict, dataclass


@dataclass
class Inferencia:
    valor: str = ""
    literal: str = ""          # lo que dice el documento, tal como lo leyó el OCR
    interpretacion: str = ""   # cómo se convirtió cada parte: 'DES MIF VENTICINGO = 2025'
    corregido: bool = False    # se toleraron errores del OCR: una persona debe verificarlo
    fuente: str = ""           # de dónde salió: 'sigla del CI', 'ciudad de emisión', 'universidad'...
    nota: str = ""             # aviso para la revisión; también va a 'advertencias'

    def __bool__(self):
        return bool(self.valor)

    def __str__(self):
        return self.valor


def valor(dato):
    """El texto del dato, sea una Inferencia o un texto."""
    return dato.valor if isinstance(dato, Inferencia) else dato


def valores(campos):
    """campo -> texto (lo que guardan los sistemas)."""
    return {clave: valor(dato) for clave, dato in campos.items()}


def detalles(campos):
    """campo -> {valor, literal, interpretacion, corregido, fuente, nota}, solo de los que explican algo."""
    return {clave: asdict(dato) for clave, dato in campos.items()
            if isinstance(dato, Inferencia) and dato.valor
            and (dato.literal or dato.interpretacion or dato.corregido or dato.fuente or dato.nota)}
