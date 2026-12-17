"""Departamentos de Bolivia con sus siglas (las del carnet: 'EXP. PD') y sus ciudades, y países (nacionalidad).

Para reconocer un lugar nuevo, agréguelo a `ciudades` de su departamento: con eso ya se deduce el departamento
cuando un documento lo menciona ('Emitido en la ciudad de Cobija' -> PANDO)."""

DEPARTAMENTOS = {
    "LA PAZ": {"siglas": ["LP", "LPZ"],
               "ciudades": ["LA PAZ", "EL ALTO", "VIACHA", "ACHACACHI", "COPACABANA", "CARANAVI", "COROICO",
                            "PATACAMAYA", "SORATA", "APOLO"]},
    "COCHABAMBA": {"siglas": ["CB", "CBBA"],
                   "ciudades": ["COCHABAMBA", "QUILLACOLLO", "SACABA", "PUNATA", "TIQUIPAYA", "COLCAPIRHUA",
                                "VILLA TUNARI", "IVIRGARZAMA", "SHINAHOTA", "CHIMORE", "AIQUILE", "CHAPARE"]},
    "SANTA CRUZ": {"siglas": ["SC", "SCZ"],
                   "ciudades": ["SANTA CRUZ", "SANTA CRUZ DE LA SIERRA", "MONTERO", "WARNES", "CAMIRI",
                                "YAPACANI", "SAN IGNACIO DE VELASCO", "PUERTO SUAREZ", "VALLEGRANDE",
                                "SAN JOSE DE CHIQUITOS", "CONCEPCION", "ANDRES IBANEZ"]},
    "ORURO": {"siglas": ["OR"], "ciudades": ["ORURO", "CHALLAPATA", "HUANUNI", "CARACOLLO"]},
    "POTOSI": {"siglas": ["PT", "PTS"], "ciudades": ["POTOSI", "UYUNI", "VILLAZON", "TUPIZA", "LLALLAGUA"]},
    "CHUQUISACA": {"siglas": ["CH", "CHQ"], "ciudades": ["SUCRE", "MONTEAGUDO", "CAMARGO", "PADILLA"]},
    "TARIJA": {"siglas": ["TJ"], "ciudades": ["TARIJA", "YACUIBA", "BERMEJO", "VILLAMONTES"]},
    "BENI": {"siglas": ["BE", "BN"],
             "ciudades": ["TRINIDAD", "RIBERALTA", "GUAYARAMERIN", "SAN BORJA", "RURRENABAQUE",
                          "SANTA ANA DEL YACUMA", "SAN IGNACIO DE MOXOS"]},
    "PANDO": {"siglas": ["PD", "PDO"],
              "ciudades": ["COBIJA", "PORVENIR", "FILADELFIA", "BOLPEBRA", "PUERTO RICO", "GONZALO MORENO",
                           "SANTA ROSA DEL ABUNA", "BELLA FLOR"]},
}

# Ciudades que se recortan del final de un nombre ('... JOSUE LA PAZ'): solo las que el OCR suele pegar.
CIUDADES_RE = (r"LA\s+PAZ|EL\s+ALTO|COBIJA|SANTA\s+CRUZ|COCHABAMBA|SUCRE|ORURO|POTOSI|TARIJA|"
               r"TRINIDAD|RIBERALTA|GUAYARAMERIN")

PAISES = [p.strip() for p in """ALEMANIA, ARGENTINA, AUSTRALIA, AUSTRIA, BELGICA, BELICE, BOLIVIA, BRASIL, CANADA,
CHILE, CHINA, COLOMBIA, COREA DEL SUR, COSTA RICA, CUBA, DINAMARCA, ECUADOR, EGIPTO, EL SALVADOR, ESPANA,
ESTADOS UNIDOS, FILIPINAS, FINLANDIA, FRANCIA, GRECIA, GUATEMALA, GUYANA, HAITI, HONDURAS, HUNGRIA, INDIA,
INDONESIA, IRLANDA, ISRAEL, ITALIA, JAMAICA, JAPON, LIBANO, MARRUECOS, MEXICO, NICARAGUA, NIGERIA, NORUEGA,
NUEVA ZELANDA, PAISES BAJOS, PANAMA, PARAGUAY, PERU, POLONIA, PORTUGAL, PUERTO RICO, REINO UNIDO,
REPUBLICA DOMINICANA, RUMANIA, RUSIA, SUDAFRICA, SUECIA, SUIZA, SURINAM, TURQUIA, UCRANIA, URUGUAY,
VENEZUELA""".split(",")]
