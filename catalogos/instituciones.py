"""Universidades bolivianas: el OCR deforma el nombre ('Amaxónica', 'Unibersidad'), así que se compara contra
esta lista y se devuelve el nombre oficial. `departamento` solo si la universidad tiene una sede única
(en las de varias sedes el departamento no se deduce de la universidad)."""

UNIVERSIDADES = {
    "UNIVERSIDAD AMAZONICA DE PANDO": {"siglas": ["UAP"], "departamento": "PANDO"},
    "UNIVERSIDAD MAYOR DE SAN ANDRES": {"siglas": ["UMSA"], "departamento": "LA PAZ"},
    "UNIVERSIDAD MAYOR DE SAN SIMON": {"siglas": ["UMSS"], "departamento": "COCHABAMBA"},
    "UNIVERSIDAD MAYOR REAL Y PONTIFICIA DE SAN FRANCISCO XAVIER DE CHUQUISACA": {"siglas": ["USFX"], "departamento": "CHUQUISACA"},
    "UNIVERSIDAD AUTONOMA GABRIEL RENE MORENO": {"siglas": ["UAGRM"], "departamento": "SANTA CRUZ"},
    "UNIVERSIDAD TECNICA DE ORURO": {"siglas": ["UTO"], "departamento": "ORURO"},
    "UNIVERSIDAD AUTONOMA TOMAS FRIAS": {"siglas": ["UATF"], "departamento": "POTOSI"},
    "UNIVERSIDAD AUTONOMA JUAN MISAEL SARACHO": {"siglas": ["UAJMS"], "departamento": "TARIJA"},
    "UNIVERSIDAD AUTONOMA DEL BENI JOSE BALLIVIAN": {"siglas": ["UABJB"], "departamento": "BENI"},
    "UNIVERSIDAD PUBLICA DE EL ALTO": {"siglas": ["UPEA"], "departamento": "LA PAZ"},
    "UNIVERSIDAD NACIONAL SIGLO XX": {"siglas": ["UNSXX"], "departamento": "POTOSI"},
    "UNIVERSIDAD CATOLICA BOLIVIANA SAN PABLO": {"siglas": ["UCB"], "departamento": ""},
    "UNIVERSIDAD ANDINA SIMON BOLIVAR": {"siglas": ["UASB"], "departamento": ""},
    "UNIVERSIDAD PRIVADA DEL VALLE": {"siglas": ["UNIVALLE"], "departamento": ""},
    "UNIVERSIDAD PRIVADA DE SANTA CRUZ DE LA SIERRA": {"siglas": ["UPSA"], "departamento": "SANTA CRUZ"},
    "UNIVERSIDAD DE AQUINO BOLIVIA": {"siglas": ["UDABOL"], "departamento": ""},
    "UNIVERSIDAD SALESIANA DE BOLIVIA": {"siglas": ["USB"], "departamento": ""},
    "UNIVERSIDAD NUR": {"siglas": [], "departamento": "SANTA CRUZ"},
    "UNIVERSIDAD PRIVADA DOMINGO SAVIO": {"siglas": ["UPDS"], "departamento": ""},
    "UNIVERSIDAD TECNICA DEL BENI": {"siglas": ["UTB"], "departamento": "BENI"},
    "ESCUELA MILITAR DE INGENIERIA": {"siglas": ["EMI"], "departamento": ""},
}
