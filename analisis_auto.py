"""Guion automático para el creador de video: al elegir visita y local se arma solo, con datos reales de ScoreLine.

Usa el mismo pronóstico que la sección de análisis NBA (`nba_analisis._pronostico`: ritmo, ataque y defensa, bajas,
cansancio, historial contra la línea y cara a cara) y lo convierte en:
  · puntos clave «TÍTULO: detalle» cortos para la pantalla (uno por línea, como los escribiría una persona),
  · una versión HABLADA de cada punto (`voz_map`): frases simples, sin símbolos ni siglas, con los números dichos como
    se dicen («menos 4 y medio», «110 a 105»), para que la voz no se trabe,
  · el gancho de la portada, el cierre, las figuras y bajas que salen en pantalla y el marcador proyectado.

Todo es lectura estadística: no promete resultados. Las bajas se leen en el momento; hay que confirmarlas antes de publicar.
"""
from __future__ import annotations

import re
import unicodedata

try:
    import streamlit as st
except Exception:  # noqa: BLE001
    st = None


# ----------------------------------------------------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------------------------------------------------
def apodo(nombre: str) -> str:
    """«Boston Celtics» → «Celtics» (así se nombran en un video)."""
    n = str(nombre or "").strip()
    return "Trail Blazers" if n.endswith("Trail Blazers") else (n.split()[-1] if n else "")


_SINGULAR = {"Heat", "Magic", "Thunder", "Jazz"}       # «el Heat gana»; el resto va en plural: «los Celtics ganan»


class _Eq:
    """Nombre de un equipo para la narración, con su artículo y la concordancia del verbo."""

    def __init__(self, nombre):
        self.n = apodo(nombre)
        self.sing = self.n in _SINGULAR

    def __str__(self):                      # «los Celtics» / «el Heat»
        return ("el " if self.sing else "los ") + self.n

    @property
    def Los(self):                          # al empezar la frase
        return ("El " if self.sing else "Los ") + self.n

    @property
    def a(self):                            # «a los Celtics» / «al Heat»
        return ("al " if self.sing else "a los ") + self.n

    def v(self, singular, plural):
        return singular if self.sing else plural


def apellido(nombre: str) -> str:
    partes = [p for p in str(nombre or "").split() if p.rstrip(".").lower() not in ("jr", "sr", "ii", "iii", "iv")]
    return partes[-1] if len(partes) > 1 else (partes[0] if partes else "")


def _norm(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


def _num(txt):
    """'-4.5' / '+4,5' / '221.5 pts' → float (None si no hay número)."""
    m = re.search(r"[-+−–]?\s*\d+(?:[.,]\d+)?", str(txt or ""))
    if not m:
        return None
    return float(m.group(0).replace(" ", "").replace(",", ".").replace("−", "-").replace("–", "-"))


def _ent(x) -> int:
    return int(round(float(x)))


def _linea_pantalla(v: float) -> str:
    return f"{v:+.1f}".replace(".0", "") if v != int(v) else f"{int(v):+d}"


def _linea_hablada(v: float) -> str:
    """-4.5 → «menos 4 y medio»; 3 → «más 3»."""
    a = abs(v)
    base = f"{int(a)} y medio" if abs(a - int(a) - 0.5) < 1e-6 else (f"{int(a)}" if a == int(a) else f"{a:g}".replace(".", " coma "))
    return ("menos " if v < 0 else "más ") + base


def _num_hablado(v: float) -> str:
    """221.5 → «221 y medio»."""
    return f"{int(v)} y medio" if abs(v - int(v) - 0.5) < 1e-6 else (f"{int(v)}" if v == int(v) else f"{v:g}".replace(".", " coma "))


def _estado_es(estado: str):
    e = str(estado or "").lower()
    if "out" in e:
        return "no juega", True
    if "doubt" in e:
        return "es casi baja", False
    return "es duda", False


# ----------------------------------------------------------------------------------------------------------------------
# Pronóstico (con caché: lo caro se calcula una vez por partido y día)
# ----------------------------------------------------------------------------------------------------------------------
def _pronostico(local_id, visita_id, dia_iso):
    import nba_analisis
    return nba_analisis._pronostico(str(local_id), str(visita_id), dia_iso)


if st is not None:
    _pronostico = st.cache_data(ttl=1800, show_spinner=False, max_entries=40)(_pronostico)


def _ids_plantel(team_id) -> dict:
    """{nombre normalizado: id} para enlazar los jugadores del pronóstico con su ficha (foto, etc.)."""
    try:
        import nba_equipos
        return {_norm(j["nombre"]): j["id"] for j in nba_equipos._plantel(team_id).get("jugadores", [])}
    except Exception:  # noqa: BLE001
        return {}


# ----------------------------------------------------------------------------------------------------------------------
# Piezas del guion
# ----------------------------------------------------------------------------------------------------------------------
def _lado_de(sel: str, eq_v: dict, eq_l: dict):
    s = _norm(sel)
    for lado, eq in (("l", eq_l), ("v", eq_v)):
        if s and (s == _norm(eq["nombre"]) or _norm(apodo(eq["nombre"])) in s or s in _norm(eq["nombre"])):
            return lado
    return None


def _claves_picks(pr, picks, eq_v, eq_l, ap):
    """Lectura del modelo sobre cada jugada que escribiste (handicap, total, ganador). Devuelve [(titulo, pantalla, voz, apoya)]."""
    out = []
    for pk in picks or []:
        m, sel, lin = pk.get("mercado"), pk.get("seleccion") or "", pk.get("linea") or ""
        if m == "Handicap":
            lado, v = _lado_de(sel, eq_v, eq_l), _num(lin)
            if not lado or v is None:
                continue
            mt = pr["margen"] if lado == "l" else -pr["margen"]          # margen proyectado del equipo elegido
            e, cub = ap[lado], mt + v > 0
            if mt > 0.5:
                pant = f"Proyectamos {e.a} ganando por {_ent(mt)}: {'cubre el' if cub else 'no llega al'} {_linea_pantalla(v)}"
                voz = (f"Nuestro modelo ve {e.a} ganando por {_ent(mt)}, y eso {'cubre' if cub else 'no alcanza para'} "
                       f"el {_linea_hablada(v)}.")
            elif mt < -0.5:
                pant = f"Proyectamos {e.a} perdiendo por {abs(_ent(mt))}: {'igual cubre' if cub else 'no cubre'} el {_linea_pantalla(v)}"
                voz = (f"El modelo ve {e.a} perdiendo por {abs(_ent(mt))}, así que {'igual cubre' if cub else 'no cubre'} "
                       f"el {_linea_hablada(v)}.")
            else:
                pant = f"Proyectamos un partido parejo: {'cubre' if cub else 'no cubre'} el {_linea_pantalla(v)}"
                voz = f"El modelo ve un partido parejo, así que {'cubre' if cub else 'no cubre'} el {_linea_hablada(v)}."
            out.append(("HANDICAP", pant, voz, cub))
            k, n = pr[f"hist_{lado}"]["ats"]
            if n >= 6 and abs(k / n - 0.5) >= 0.15:          # solo si es una tendencia de verdad (7 de 10, 2 de 10…)
                out.append(("TENDENCIA", f"{e.Los} {e.v('cubrió', 'cubrieron')} el handicap en {k} de sus últimos {n}",
                            f"{e.Los} {e.v('cubrió', 'cubrieron')} el hándicap en {k} de sus últimos {n} partidos.", None))
        elif m == "Total":
            v = _num(lin)
            if v is None:
                continue
            v = abs(v)
            mas = "menos" not in _norm(sel)
            tot = pr["total"]
            apoya = (tot > v) if mas else (tot < v)
            pant = f"Proyectamos {_ent(tot)} puntos: {'por encima' if tot > v else 'por debajo'} de {v:g}"
            voz = f"Proyectamos {_ent(tot)} puntos en total, {'por encima' if tot > v else 'por debajo'} de {_num_hablado(v)}."
            out.append(("TOTAL", pant, voz, apoya))
            ks = [pr[f"hist_{x}"]["over"] for x in ("l", "v")]
            k, n = ks[0][0] + ks[1][0], ks[0][1] + ks[1][1]
            if n >= 10 and abs(k / n - 0.5) >= 0.15:
                arriba = k / n > 0.5
                kk = k if arriba else n - k
                out.append(("TENDENCIA DEL TOTAL", f"Sus partidos se fueron por {'encima' if arriba else 'debajo'} en {kk} de {n}",
                            f"Entre los dos, sus partidos se fueron por {'encima' if arriba else 'debajo'} en {kk} de {n}.", None))
        elif m == "Moneyline":
            lado = _lado_de(sel, eq_v, eq_l)
            if not lado:
                continue
            p = pr["p_local"] if lado == "l" else 1 - pr["p_local"]
            pct = _ent(p * 100)
            e = ap[lado]
            out.append(("MONEYLINE", f"{e.Los} {e.v('gana', 'ganan')} en el {pct}% de nuestras simulaciones",
                        f"{e.Los} {e.v('gana', 'ganan')} en el {pct} por ciento de nuestras simulaciones.", p > 0.5))
    return out


def _bajas(pr, ap):
    """[(lado, nombre, estado_es, fuera, ppg)] de las bajas con peso (más de 8 puntos por partido), de mayor a menor."""
    out = []
    for lado in ("l", "v"):
        jug = pr.get(f"jug_{lado}") or {}
        por_n = {_norm(d["nombre"]): d for d in jug.values()}
        for b in pr.get(f"raw_bajas_{lado}") or []:
            d = por_n.get(_norm(b.get("Jugador")))
            if not d or (d.get("ppg") or 0) < 8:
                continue
            est, fuera = _estado_es(b.get("Estado"))
            out.append((lado, d["nombre"], est, fuera, float(d["ppg"])))
    return sorted(out, key=lambda x: (-x[3], -x[4]))


def _forma(pr, ap):
    """El equipo con la racha más llamativa de sus últimos 5: (lado, ganados, n) o None."""
    mejor = None
    for lado in ("l", "v"):
        ult = (pr.get(f"mh_{lado}") or [])[-5:]
        if len(ult) < 5:
            continue
        g = sum(1 for x in ult if x["m"] > 0)
        fuerza = abs(g - 2.5)
        if fuerza >= 1.5 and (not mejor or fuerza > mejor[3]):
            mejor = (lado, g, len(ult), fuerza)
    return mejor


def _descanso(pr, ap):
    def lectura(f):
        if not f:
            return None
        if f.get("b2b"):
            return "su segundo partido en dos noches"
        if f.get("tres4"):
            return "su tercer partido en cuatro noches"
        return None
    rl, rv = lectura(pr.get("fat_l")), lectura(pr.get("fat_v"))
    if rl and rv and rl == rv:
        return f"Los dos llegan con poco descanso: {rl.replace('su ', '')}", \
               f"Ojo, que los dos llegan cansados: es {rl}."
    if rl or rv:
        lado, r = ("l", rl) if rl else ("v", rv)
        e, o = ap[lado], ap["v" if lado == "l" else "l"]
        return f"{e.Los} {e.v('juega', 'juegan')} {r}; {o} {o.v('llega', 'llegan')} más {o.v('descansado', 'descansados')}", \
               f"{e.Los} {e.v('juega', 'juegan')} {r}, y {o} {o.v('llega', 'llegan')} más {o.v('descansado', 'descansados')}."
    f = pr.get("fat_v") or {}
    if (f.get("gira") or 0) >= 4:
        e = ap["v"]
        return f"{e.Los} {e.v('lleva', 'llevan')} {f['gira']} partidos seguidos de visita", \
               f"{e.Los} {e.v('lleva', 'llevan')} {f['gira']} partidos seguidos fuera de casa."
    return None


def _cara_a_cara(pr, ap):
    h = pr.get("h2h") or []
    if not h:
        return None
    u = h[-1]
    pl, pv = int(u["pl"]), int(u["pv"])
    e, a, b = (ap["l"], pl, pv) if pl > pv else (ap["v"], pv, pl)
    extra = f" ({len(h)} cruces esta temporada)" if len(h) > 1 else ""
    return (f"La última vez {e.v('ganó', 'ganaron')} {e} {a}-{b}{extra}",
            f"La última vez que se vieron {e.v('ganó', 'ganaron')} {e}, {a} a {b}.")


def _duelo_stat(pr, ap):
    """El dato de estilo más desequilibrado (triples, rebotes, pintura…) entre los dos."""
    mejor = None
    nombres = {"Triples": "triples", "Rebotes": "rebotes", "Asistencias": "asistencias", "Puntos en la pintura": "puntos en la pintura"}
    for fila in pr.get("duelo") or []:
        try:
            nom, vl, vv, mas_mejor = fila[0], float(fila[1]), float(fila[2]), bool(fila[3])
        except Exception:  # noqa: BLE001
            continue
        if nom not in nombres or not mas_mejor or min(vl, vv) <= 0:
            continue
        dif = abs(vl - vv) / min(vl, vv)
        if dif >= 0.08 and (not mejor or dif > mejor[0]):
            mejor = (dif, nombres[nom], vl, vv)
    if not mejor:
        return None
    _, que, vl, vv = mejor
    lado = "l" if vl > vv else "v"
    a, b = (vl, vv) if lado == "l" else (vv, vl)
    e, o = ap[lado], ap["v" if lado == "l" else "l"]
    return (f"{e.Los} {e.v('promedia', 'promedian')} {_ent(a)} {que}; {o}, {_ent(b)}",
            f"{e.Los} {e.v('promedia', 'promedian')} {_ent(a)} {que} por partido, y {o} solo {_ent(b)}.")


# ----------------------------------------------------------------------------------------------------------------------
# Generador
# ----------------------------------------------------------------------------------------------------------------------
def generar(eq_v: dict, eq_l: dict, picks: list, fecha) -> dict:
    """Arma el guion del video. `eq_v`/`eq_l` = equipos de `nba_equipos._equipos()` ({id, nombre, abbr, color})."""
    dia = fecha.isoformat() if hasattr(fecha, "isoformat") else (str(fecha) if fecha else None)
    pr = _pronostico(eq_l["id"], eq_v["id"], dia)
    if not pr:
        raise RuntimeError("no hay suficientes partidos recientes de alguno de los dos equipos para analizarlo")
    ap = {"l": _Eq(eq_l["nombre"]), "v": _Eq(eq_v["nombre"])}

    claves = []                                       # (titulo, pantalla, voz)
    lect = _claves_picks(pr, picks, eq_v, eq_l, ap)
    claves += [(t, p, v) for t, p, v, _ in lect]
    bajas = _bajas(pr, ap)
    for lado, nom, est, fuera, ppg in bajas[:2]:
        claves.append(("BAJA", f"{apellido(nom)} ({ap[lado].n}) {est}: {_ent(ppg)} puntos por partido",
                       f"{apellido(nom)} {est} en {ap[lado]}, y promedia {_ent(ppg)} puntos."))
    fo = _forma(pr, ap)
    if fo:
        lado, g, n, _ = fo
        e = ap[lado]
        if g >= 3:
            claves.append(("FORMA", f"{e.Los} {e.v('ganó', 'ganaron')} {g} de sus últimos {n}",
                           f"{e.Los} {e.v('ganó', 'ganaron')} {g} de sus últimos {n}."))
        else:
            claves.append(("FORMA", f"{e.Los} {e.v('perdió', 'perdieron')} {n - g} de sus últimos {n}",
                           f"{e.Los} {e.v('perdió', 'perdieron')} {n - g} de sus últimos {n}."))
    de = _descanso(pr, ap)
    if de:
        claves.append(("DESCANSO",) + de)
    ca = _cara_a_cara(pr, ap)
    if ca:
        claves.append(("CARA A CARA",) + ca)
    du = _duelo_stat(pr, ap)
    if du:
        claves.append(("ATAQUE",) + du)
    if not lect:                                      # sin jugadas escritas: la proyección del modelo es la clave
        tot = pr["total"]
        claves.insert(0, ("PROYECCIÓN", f"Proyectamos {_ent(tot)} puntos entre los dos",
                          f"Proyectamos {_ent(tot)} puntos entre los dos equipos."))

    lineas = [f"{t}: {p}." for t, p, _ in claves]
    voz_map = {p: v for _, p, v in claves}

    # gancho: lo más llamativo, en pocas palabras (es lo primero que se ve y se oye)
    nl, nv = ap["l"].n, ap["v"].n
    estrella = next((b for b in bajas if b[3] and b[4] >= 18), None)
    if estrella:
        e = ap[estrella[0]]
        gancho = f"{e.Los} sin {apellido(estrella[1])}: ¿{e.v('le', 'les')} alcanza?"
    elif fo and (fo[1] >= 4 or fo[1] <= 1):
        e = ap[fo[0]]
        gancho = (f"{e.Los} {e.v('llega', 'llegan')} con {fo[1]} triunfos en 5" if fo[1] >= 4
                  else f"{e.Los} {e.v('llega', 'llegan')} en caída libre")
    else:
        gancho = f"{nv} contra {nl}: los números hablan"
    gancho_alt = f"{nv} contra {nl}: esto dicen los números"

    apoyos = [a for _, _, _, a in lect if a is not None]
    if apoyos and all(apoyos):
        cierre = "Mi lectura: los números la respaldan. ¿Tú qué ves?"
    elif apoyos and not any(apoyos):
        cierre = "Ojo: los números no la respaldan. ¿Tú qué harías?"
    else:
        cierre = f"¿{nv} o {nl}? Comenta."

    # jugadores en pantalla: la figura de cada equipo (que juegue) y las bajas importantes
    jugadores = []
    fuera_n = {_norm(b[1]) for b in bajas if b[3]}
    for lado, eq in (("v", eq_v), ("l", eq_l)):
        ids = _ids_plantel(eq["id"])
        top = sorted((pr.get(f"jug_{lado}") or {}).values(), key=lambda d: -(d.get("ppg") or 0))
        fig = next((d for d in top if _norm(d["nombre"]) not in fuera_n), None)
        if fig:
            jugadores.append({"nombre": fig["nombre"], "id": ids.get(_norm(fig["nombre"])), "ppg": round(float(fig["ppg"]), 1),
                              "rol": "figura", "lado": lado, "equipo": ap[lado].n})
        for b in bajas:
            if b[0] == lado and (b[3] or b[4] >= 15) and sum(j["rol"] == "baja" for j in jugadores) < 2:
                jugadores.append({"nombre": b[1], "id": ids.get(_norm(b[1])), "ppg": round(b[4], 1), "rol": "baja",
                                  "fuera": b[3], "lado": lado, "equipo": ap[lado].n})

    fechas = [x.get("fecha") for k in ("mh_l", "mh_v") for x in (pr.get(k) or []) if x.get("fecha")]
    avisos = ["Guion generado con datos de ESPN y el modelo de ScoreLine. Léelo antes de publicar: es una lectura "
              "estadística, no una promesa de resultado."]
    if bajas:
        avisos.append("Bajas leídas ahora mismo: " + ", ".join(f"{b[1]} ({b[2]})" for b in bajas[:4]) + ". Confírmalas antes de publicar.")
    if not picks or not lect:
        avisos.append("Escribe la línea de tu handicap o total y el guion añade la lectura del modelo sobre tu jugada.")

    return {"texto": "\n".join(lineas), "texto_claves": "\n".join(lineas[:4]), "texto_corto": "\n".join(lineas[:3]),
            "texto_viral": "\n".join(lineas[:4]), "gancho": gancho, "gancho_alt": gancho_alt, "cierre": cierre,
            "voz_map": voz_map, "jugadores": jugadores, "datos_al": max(fechas) if fechas else "",
            "proyeccion": {"pts_v": pr["pts_v"], "pts_l": pr["pts_l"], "prob_l": round(pr["p_local"] * 100, 1)},
            "avisos": avisos}
