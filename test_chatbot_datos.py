import chatbot_datos as cd

EQUIPOS = [
    {"id": "13", "abbr": "LAL", "nombre": "Los Angeles Lakers"},
    {"id": "12", "abbr": "LAC", "nombre": "LA Clippers"},
    {"id": "2", "abbr": "BOS", "nombre": "Boston Celtics"},
    {"id": "20", "abbr": "PHI", "nombre": "Philadelphia 76ers"},
    {"id": "22", "abbr": "POR", "nombre": "Portland Trail Blazers"},
    {"id": "16", "abbr": "MIN", "nombre": "Minnesota Timberwolves"},
]
JUGADORES = [
    {"id": "1966", "nombre": "LeBron James", "equipo": "LAL"},
    {"id": "3945274", "nombre": "Luka Dončić", "equipo": "LAL"},
    {"id": "4277905", "nombre": "Jaren Jackson Jr.", "equipo": "MEM"},
    {"id": "1", "nombre": "Jalen Williams", "equipo": "OKC"},
    {"id": "2", "nombre": "Grant Williams", "equipo": "CHA"},
]
IE, IJ = cd.indice_equipos(EQUIPOS), cd.indice_jugadores(JUGADORES)


def _det(t):
    return cd.detectar(t, IE, IJ, EQUIPOS)


def test_detecta_equipo_por_apodo_y_nombre():
    assert [e["id"] for e in _det("¿Cuántas veces los Lakers pasaron 115?")["equipos"]] == ["13"]
    assert [e["id"] for e in _det("boston celtics vs sixers")["equipos"]] == ["2", "20"]
    assert [e["id"] for e in _det("como vienen los trail blazers")["equipos"]] == ["22"]


def test_siglas_solo_en_mayusculas():
    assert _det("partido por la noche, min 10")["equipos"] == []
    assert [e["id"] for e in _det("POR vs MIN")["equipos"]] == ["22", "16"]


def test_detecta_jugador_con_apellido_unico_y_sin_tildes():
    assert _det("¿cuántos puntos promedia doncic?")["jugador"]["id"] == "3945274"
    assert _det("Jaren Jackson Jr. rebotes")["jugador"]["id"] == "4277905"
    assert _det("¿cómo viene williams?")["jugador"] is None        # apellido repetido: ambiguo
    assert _det("Jalen Williams puntos")["jugador"]["id"] == "1"


def test_leer_consulta_equipo():
    q = cd.leer_consulta("¿Cuántas veces los Lakers pasaron 115,5 puntos en los últimos 10?", False)
    assert (q["campo"], q["linea"], q["mas"], q["ventana"]) == ("pf", 115.5, True, 10)
    assert cd.leer_consulta("total de 225 en el partido", False)["campo"] == "total"
    assert cd.leer_consulta("los celtics 230", False)["campo"] == "total"          # línea alta: total del partido
    assert cd.leer_consulta("puntos recibidos menos de 110", False)["campo"] == "pc"
    assert cd.leer_consulta("menos de 110 puntos", False)["mas"] is False
    assert cd.leer_consulta("¿cómo vienen en 2026?", False)["linea"] is None       # un año no es una línea


def test_leer_consulta_jugador():
    assert cd.leer_consulta("rebotes de LeBron", True)["campo"] == "REB"
    assert cd.leer_consulta("puntos, rebotes y asistencias", True)["campo"] == "P+R+A"
    assert cd.leer_consulta("cuántos triples mete", True)["campo"] == "3PM"


SERIE = [
    {"pf": 110, "pc": 100, "margen": 10, "sede": "home", "etq": "vs BOS"},
    {"pf": 120, "pc": 118, "margen": 2, "sede": "away", "etq": "@ PHI"},
    {"pf": 99, "pc": 105, "margen": -6, "sede": "home", "etq": "vs MIN"},
    {"pf": 116, "pc": 101, "margen": 15, "sede": "away", "etq": "@ POR"},
    {"pf": 118, "pc": 111, "margen": 7, "sede": "home", "etq": "vs LAC"},
]


def test_calcular_frecuencia_racha_y_sedes():
    c = cd.calcular(SERIE, "pf", 112.5, True)
    assert (c["k"], c["n"], c["pct"], c["racha"]) == (3, 5, 60, 2)
    assert round(c["loc"], 2) == round((110 + 99 + 118) / 3, 2)
    assert cd.calcular(SERIE, "pf", 110, True)["n"] == 4                   # empate exacto no cuenta
    assert cd.calcular(SERIE, "pf", None, True)["linea"] == 116.5         # mediana 116 → ,5
    assert cd.calcular(SERIE, "reb", 40, True) is None


def test_textos():
    q = {"campo": "pf", "mercado": "puntos del equipo", "linea": 112.5, "mas": True, "ventana": None}
    txt = cd.respuesta_local("Los Angeles Lakers", SERIE, q)
    assert "**3 de sus últimos 5**" in txt and "112,5" in txt
    ctx = cd.bloque_contexto("Los Angeles Lakers", SERIE, q)
    assert "en 3 de 5 partidos (60%)" in ctx and "Racha actual: 2" in ctx
