"""Pronóstico del «Partido del día»: probabilidades 1X2 (o ganador en NBA) y el panel que se abre al votar.

Fútbol — modelo de Poisson calibrado con el mercado:
  · goles esperados totales = línea de total (p. ej. 2,5) + 0,15;
  · el reparto entre local y visita se ajusta hasta que la probabilidad de victoria del equipo nombrado en la cuota
    («ARS +105») coincida con la implícita en esa cuota (sin el margen de la casa);
  · en vivo: marcador actual + goles que faltan, con los goles esperados escalados al tiempo que queda.
NBA — margen final ~ Normal(−hándicap, 12 pts); en vivo se suma la ventaja actual y se escala por el tiempo que queda.
Partido terminado: el resultado real (100 %).
"""
from __future__ import annotations

import math
import re
from html import escape as _esc

import streamlit as st

SIGMA_NBA = 12.0


# ================================================================ modelo
def _pois(k: int, lam: float) -> float:
    return math.exp(-lam) * lam ** k / math.factorial(k)


def futbol_1x2(lh: float, la: float, gh: int = 0, ga: int = 0, max_goles: int = 10) -> dict:
    """Probabilidades del resultado FINAL con `gh`-`ga` ya marcados y lh/la goles esperados por jugarse."""
    ph = [_pois(k, lh) for k in range(max_goles + 1)]
    pa = [_pois(k, la) for k in range(max_goles + 1)]
    p1 = px = p2 = over = btts = 0.0
    marcadores = []
    for i, a in enumerate(ph):
        for j, b in enumerate(pa):
            p = a * b
            fh, fa = gh + i, ga + j
            if fh > fa:
                p1 += p
            elif fh == fa:
                px += p
            else:
                p2 += p
            over += p if fh + fa >= 3 else 0
            btts += p if fh > 0 and fa > 0 else 0
            marcadores.append((fh, fa, p))
    tot = p1 + px + p2 or 1
    marcadores.sort(key=lambda t: -t[2])
    return {"1": p1 / tot, "X": px / tot, "2": p2 / tot, "over25": over / tot, "btts": btts / tot,
            "marcadores": [(h, a, p / tot) for h, a, p in marcadores[:5]]}


def _gana(lam_yo: float, lam_rival: float) -> float:
    r = futbol_1x2(lam_yo, lam_rival)
    return r["1"]


def repartir_goles(total: float, p_gana: float) -> tuple[float, float]:
    """(λ del equipo, λ del rival) con λ+λ = total y P(gana el equipo) = p_gana (búsqueda binaria)."""
    lo, hi = 0.02, 0.98
    for _ in range(40):
        s = (lo + hi) / 2
        if _gana(s * total, (1 - s) * total) < p_gana:
            lo = s
        else:
            hi = s
    s = (lo + hi) / 2
    return s * total, (1 - s) * total


def minuto_futbol(hora: str) -> int | None:
    """«47'» → 47 · «45'+1'» → 46 · «HT»/«Descanso» → 45. None si no se reconoce."""
    t = str(hora or "")
    if re.search(r"\b(HT|Descanso|Entretiempo)\b", t, re.I):
        return 45
    m = re.search(r"(\d{1,3})'\s*(?:\+\s*(\d{1,2}))?", t)
    if not m:
        return None
    return int(m.group(1)) + int(m.group(2) or 0)


def _phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def jugado_nba(hora: str) -> float | None:
    """Fracción del partido ya jugada (0..1) a partir de «5:21 · Cuarto 3», «Descanso», «Fin de Cuarto 1»…"""
    t = str(hora or "")
    if re.search(r"Descanso|Halftime", t, re.I):
        return 0.5
    if re.search(r"Prórroga|OT", t):
        return 0.99
    q = re.search(r"Cuarto\s*(\d)", t)
    if not q:
        return None
    n = int(q.group(1))
    if re.search(r"Fin de", t):
        return min(1.0, n / 4)
    reloj = re.search(r"(\d{1,2}):(\d{2})", t)
    resta = (int(reloj.group(1)) + int(reloj.group(2)) / 60) if reloj else 6.0
    return max(0.0, min(0.99, ((n - 1) * 12 + (12 - resta)) / 48))


def _num(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def calcular(m: dict) -> dict:
    """Pronóstico del partido `m` (formato de inicio._extraer_partidos)."""
    import pronosticos as pr
    futbol = "NBA" not in str(m.get("deporte") or "")
    estado = m.get("state") or "pre"
    gh, ga = _num(m["home"].get("score")), _num(m["away"].get("score"))
    linea = str(m.get("linea_txt") or "").strip()
    total = _num(m.get("linea_total"))
    fuente = []

    if estado == "post" and gh is not None and ga is not None:
        k = "1" if gh > ga else ("2" if ga > gh else "X")
        p = {"1": 0.0, "X": 0.0, "2": 0.0} if futbol else {"1": 0.0, "2": 0.0}
        p[k] = 1.0
        return {"futbol": futbol, "estado": "post", "p": p, "fav": k, "marcadores": [(int(gh), int(ga), 1.0)],
                "over25": float(gh + ga >= 3), "btts": float(gh > 0 and ga > 0), "fuente": "Resultado final.",
                "proy": (gh, ga)}

    if futbol:
        tot = (total if total and 0.5 <= total <= 6 else 2.5) + 0.15
        p_nombrado, lado = None, None
        r = re.match(r"^\s*(.+?)\s*([+-]\d{3,4})\s*$", linea)
        if r:
            lado = pr._equipo_de_linea(r.group(1), m)
            if lado:
                p_nombrado = pr._prob_moneyline(float(r.group(2)))
        if lado and p_nombrado:
            yo, rival = repartir_goles(tot, p_nombrado)
            lh, la = (yo, rival) if lado == "home" else (rival, yo)
            fuente.append(f"cuota {linea}")
        else:
            lh, la = tot * 0.55, tot * 0.45   # sin cuota: ventaja de localía típica
            fuente.append("ventaja de localía")
        fuente.append(f"total {str(total or 2.5).replace('.', ',')} goles")
        base_h = base_a = 0
        minuto = None
        if estado == "in" and gh is not None and ga is not None:
            minuto = minuto_futbol(m.get("hora")) or 45
            resta = max(0.02, (95 - minuto) / 95)
            lh, la = lh * resta, la * resta
            base_h, base_a = int(gh), int(ga)
            fuente.append(f"marcador {base_h}-{base_a} al minuto {minuto}")
        res = futbol_1x2(lh, la, base_h, base_a)
        p = {"1": res["1"], "X": res["X"], "2": res["2"]}
        return {"futbol": True, "estado": estado, "p": p, "fav": max(p, key=p.get), "marcadores": res["marcadores"],
                "over25": res["over25"], "btts": res["btts"], "minuto": minuto,
                "fuente": "Modelo de Poisson con " + ", ".join(fuente) + "."}

    # NBA
    import favoritos_datos as fd
    sp = fd.spread_local(linea, m["home"].get("abrev")) if linea else None
    T = total if total and 150 <= total <= 300 else 225.0
    sp = sp if sp is not None else -2.0   # sin línea: ventaja de localía (~2 pts)
    fuente.append(f"hándicap {linea}" if linea else "ventaja de localía")
    fuente.append(f"total {str(T).replace('.', ',')}")
    proy_h, proy_a = (T - sp) / 2, (T + sp) / 2
    media, sigma = -sp, SIGMA_NBA
    if estado == "in" and gh is not None and ga is not None:
        f = jugado_nba(m.get("hora"))
        if f is not None:
            resto = 1 - f
            media = (gh - ga) + (-sp) * resto
            sigma = max(1.5, SIGMA_NBA * math.sqrt(resto))
            proy_h, proy_a = gh + (T - sp) / 2 * resto, ga + (T + sp) / 2 * resto
            fuente.append(f"marcador {int(gh)}-{int(ga)} con el {round(100 * f)} % jugado")
    p1 = _phi(media / sigma)
    p = {"1": p1, "2": 1 - p1}
    return {"futbol": False, "estado": estado, "p": p, "fav": max(p, key=p.get), "proy": (proy_h, proy_a),
            "fuente": "Margen normal (σ = 12 pts) con " + ", ".join(fuente) + "."}


def cuota_justa(p: float) -> str:
    return "—" if p <= 0.005 else f"{1 / p:.2f}".replace(".", ",")


def pct(p: float) -> str:
    return f"{round(100 * p)}%"


# ================================================================ barra de la tarjeta
def barra_html(m: dict, pron: dict) -> str:
    """Barra de probabilidades para la tarjeta «Partido del día» (3 tramos en fútbol, 2 en NBA)."""
    h_ab = _esc((m["home"].get("abrev") or m["home"]["nombre"][:3]).upper())
    a_ab = _esc((m["away"].get("abrev") or m["away"]["nombre"][:3]).upper())
    p = pron["p"]
    if pron["futbol"]:
        etiquetas = (f'<span><small>{h_ab}</small> {pct(p["1"])}</span><span class="sl-prob-title">Empate {pct(p["X"])}</span>'
                     f'<span>{pct(p["2"])} <small>{a_ab}</small></span>')
        tramos = (f'<div class="sl-prob-home" style="width:{100 * p["1"]:.1f}%"></div>'
                  f'<div class="sl-prob-draw" style="width:{100 * p["X"]:.1f}%"></div>'
                  f'<div class="sl-prob-away" style="width:{100 * p["2"]:.1f}%"></div>')
    else:
        etiquetas = (f'<span><small>{h_ab}</small> {pct(p["1"])}</span><span class="sl-prob-title">Prob. de victoria</span>'
                     f'<span>{pct(p["2"])} <small>{a_ab}</small></span>')
        tramos = (f'<div class="sl-prob-home" style="width:{100 * p["1"]:.1f}%"></div>'
                  f'<div class="sl-prob-away" style="width:{100 * p["2"]:.1f}%"></div>')
    return (f'<div class="sl-prob-wrap potd-prob"><div class="sl-prob-labels">{etiquetas}</div>'
            f'<div class="sl-prob-bar">{tramos}</div></div>')


# ================================================================ panel al votar
def _escudo(t: dict) -> str:
    if t.get("logo"):
        return f'<img src="{_esc(t["logo"], quote=True)}" alt="">'
    return f'<b>{_esc((t.get("abrev") or t.get("nombre") or "?")[:3].upper())}</b>'


def _veredicto(voto: str, pron: dict, nombres: dict) -> str:
    """Frase que compara el voto con el modelo (o con el resultado, si el partido ya terminó)."""
    p, fav = pron["p"], pron["fav"]
    res = lambda k: "empate" if k == "X" else f"victoria de {nombres[k]}"   # noqa: E731
    if pron["estado"] == "post":
        if voto == fav:
            return f'<div class="pp-ver is-ok"><b>✓ Acertaste.</b> El partido terminó en {_esc(res(fav))}.</div>'
        return f'<div class="pp-ver is-no"><b>✕ No se dio.</b> El partido terminó en {_esc(res(fav))}.</div>'
    if voto == fav:
        return (f'<div class="pp-ver is-ok"><b>Coincides con ScoreLine.</b> La {_esc(res(voto))} es lo más probable '
                f'({pct(p[voto])}).</div>'.replace("La empate", "El empate"))
    return (f'<div class="pp-ver is-contra"><b>Vas contra la corriente.</b> El modelo le da {pct(p[voto])} a la '
            f'{_esc(res(voto))}; lo más probable es la {_esc(res(fav))} ({pct(p[fav])}).</div>'
            .replace("a la empate", "al empate").replace("es la empate", "es el empate"))


def panel_html(m: dict, pron: dict, voto: str, es_pro: bool) -> str:
    h, a = m["home"], m["away"]
    nombres = {"1": h["nombre"], "X": "Empate", "2": a["nombre"]}
    cortos = {"1": (h.get("abrev") or h["nombre"][:3]).upper(), "X": "Empate", "2": (a.get("abrev") or a["nombre"][:3]).upper()}
    marcador = (f'{_esc(str(h.get("score")))} - {_esc(str(a.get("score")))}' if m.get("state") in ("in", "post") else "vs")
    estado = {"in": f'<span class="pp-live"><i></i>En vivo · {_esc(m.get("hora", ""))}</span>',
              "post": '<span class="pp-fin">Finalizado</span>'}.get(m.get("state"), f'<span class="pp-pre">{_esc(m.get("hora", ""))}</span>')
    cab = (f'<div class="pp-head"><div class="pp-eq">{_escudo(h)}<span>{_esc(h["nombre"])}</span></div>'
           f'<div class="pp-mid"><strong>{marcador}</strong>{estado}<small>{_esc(m.get("liga", ""))}</small></div>'
           f'<div class="pp-eq">{_escudo(a)}<span>{_esc(a["nombre"])}</span></div></div>')
    p = pron["p"]
    opciones = ["1", "X", "2"] if pron["futbol"] else ["1", "2"]
    tarjetas = []
    for k in opciones:
        etiquetas = ""
        if k == voto:
            etiquetas += '<em class="is-voto">Tu voto</em>'
        if k == pron["fav"] and pron["estado"] != "post":
            etiquetas += '<em class="is-fav">Favorito</em>'
        tarjetas.append(
            f'<div class="pp-op{" is-voto" if k == voto else ""}{" is-fav" if k == pron["fav"] else ""}">'
            f'<div class="pp-op-top"><span>{_esc(cortos[k])}</span><div>{etiquetas}</div></div>'
            f'<strong>{pct(p[k])}</strong><div class="pp-op-bar"><i style="width:{100 * p[k]:.1f}%"></i></div>'
            f'<small>Cuota justa <b>{cuota_justa(p[k])}</b></small></div>')
    bloque = f'<div class="pp-ops n{len(opciones)}">{"".join(tarjetas)}</div>'

    if pron["futbol"]:
        if es_pro:
            chips = "".join(f'<span class="pp-chip"><b>{hh}-{aa}</b>{pct(pp)}</span>' for hh, aa, pp in pron["marcadores"])
            extra = (f'<div class="pp-sec"><h5>Marcadores más probables</h5><div class="pp-chips">{chips}</div></div>'
                     f'<div class="pp-sec pp-mk"><div><span>Más de 2,5 goles</span><b>{pct(pron["over25"])}</b></div>'
                     f'<div><span>Ambos anotan</span><b>{pct(pron["btts"])}</b></div></div>')
        else:   # sin los números en el HTML: el desenfoque no se puede saltar mirando el código
            chips = "".join(f'<span class="pp-chip"><b>{x}</b>··%</span>' for x in ("1-0", "1-1", "2-1", "0-0", "2-0"))
            extra = (f'<div class="pp-sec pp-lock"><h5>Marcadores más probables · Más de 2,5 · Ambos anotan</h5>'
                     f'<div class="pp-chips pp-blur">{chips}</div><div class="pp-lock-tag">✦ Pro</div></div>')
    else:
        ph_, pa_ = pron["proy"]
        extra = (f'<div class="pp-sec pp-mk"><div><span>Marcador proyectado</span><b>{round(ph_)} - {round(pa_)}</b></div>'
                 f'<div><span>Total proyectado</span><b>{round(ph_ + pa_)}</b></div>'
                 f'<div><span>Margen esperado</span><b>{_esc(cortos["1"] if ph_ >= pa_ else cortos["2"])} por '
                 f'{max(1, abs(round(ph_ - pa_)))}</b></div></div>')
    return (f'<div class="pp">{cab}{_veredicto(voto, pron, nombres)}{bloque}{extra}'
            f'<div class="pp-fuente"><b>Cómo lo calculamos:</b> {_esc(pron["fuente"])} La cuota justa es 1 ÷ probabilidad: '
            f'si una casa paga más que eso, la apuesta tiene valor según el modelo.</div>'
            f'<div class="pp-pie">Probabilidades estimadas, no garantías · +18</div></div>')


@st.dialog("Pronóstico ScoreLine", width="large")
def abrir(m: dict) -> None:
    import planes
    st.markdown(CSS, unsafe_allow_html=True)
    pron = calcular(m)
    opciones = ["1", "X", "2"] if pron["futbol"] else ["1", "2"]
    nombres = {"1": (m["home"].get("abrev") or m["home"]["nombre"][:3]).upper(), "X": "Empate",
               "2": (m["away"].get("abrev") or m["away"]["nombre"][:3]).upper()}
    if st.session_state.get("potd_voto") not in opciones:
        st.session_state["potd_voto"] = pron["fav"]
    st.session_state.setdefault("pp_voto", st.session_state["potd_voto"])
    if st.session_state["pp_voto"] not in opciones:
        st.session_state["pp_voto"] = st.session_state["potd_voto"]
    voto = st.segmented_control("Tu pronóstico", opciones, key="pp_voto", format_func=nombres.get,
                                label_visibility="collapsed") or st.session_state["potd_voto"]
    st.session_state["potd_voto"] = voto   # cambiar el voto aquí lo cambia también en la tarjeta
    es_pro = planes.es_pro()
    st.markdown(panel_html(m, pron, voto, es_pro), unsafe_allow_html=True)
    if pron["futbol"] and not es_pro:
        if st.button("✦ Ver marcadores y mercados con Pro", key="pp_pro", use_container_width=True):
            st.session_state["_abrir_modal_pro"] = "Marcadores más probables y mercados de goles del pronóstico ScoreLine."
            st.rerun()


CSS = """
<style>
html body [class*="st-key-pp_voto"], html body [class*="st-key-pp_voto"] [data-testid="stButtonGroup"],
html body [class*="st-key-pp_voto"] [role="radiogroup"] { width: 100% !important; max-width: 100% !important; display: flex !important; }
html body [class*="st-key-pp_voto"] [role="radiogroup"] > button { flex: 1 1 0 !important; min-width: 0 !important; max-width: none !important;
  justify-content: center !important; min-height: 40px !important; font-weight: 600 !important; }
html body [class*="st-key-pp_voto"] [role="radiogroup"] > button :is(p, div, span) { overflow: visible !important;
  text-overflow: clip !important; white-space: nowrap !important; max-width: none !important; }
.pp { margin-top: 4px; }
.pp-head { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 10px; padding: 14px; border-radius: 14px;
  background: linear-gradient(135deg, #F5F3FF, #FFFFFF 60%); border: 1px solid #E0E7FF; }
.pp-eq { display: flex; flex-direction: column; align-items: center; gap: 6px; text-align: center; min-width: 0; }
.pp-eq img { width: 48px; height: 48px; object-fit: contain; filter: drop-shadow(0 6px 8px rgba(9, 9, 11, .12)); }
.pp-eq b { width: 48px; height: 48px; border-radius: 50%; display: grid; place-items: center; background: #EEF2FF; color: #4338CA; }
.pp-eq span { font-weight: 700; color: #18181B; font-size: .9rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
.pp-mid { display: flex; flex-direction: column; align-items: center; gap: 4px; }
.pp-mid strong { font-size: 1.7rem; font-weight: 800; color: #18181B; letter-spacing: -.02em; font-variant-numeric: tabular-nums; }
.pp-mid small { color: #A1A1AA; font-size: .7rem; }
.pp-live, .pp-fin, .pp-pre { font-size: .7rem; font-weight: 700; padding: 2px 8px; border-radius: 999px; }
.pp-live { color: #DC2626; background: #FEF2F2; display: inline-flex; align-items: center; gap: 5px; }
.pp-live i { width: 6px; height: 6px; border-radius: 50%; background: currentColor; animation: pp-pulso 1.4s ease-in-out infinite; }
@keyframes pp-pulso { 50% { opacity: .3; } }
.pp-fin { color: #52525B; background: #F4F4F5; } .pp-pre { color: #4F46E5; background: #EEF2FF; }
.pp-ver { margin: 12px 0; padding: 10px 12px; border-radius: 10px; font-size: .84rem; line-height: 1.4; }
.pp-ver.is-ok { background: #F0FDF4; color: #166534; border: 1px solid #BBF7D0; }
.pp-ver.is-contra { background: #FFFBEB; color: #92400E; border: 1px solid #FDE68A; }
.pp-ver.is-no { background: #FEF2F2; color: #991B1B; border: 1px solid #FECACA; }
.pp-ops { display: grid; gap: 10px; }
.pp-ops.n3 { grid-template-columns: repeat(3, minmax(0, 1fr)); } .pp-ops.n2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.pp-op { position: relative; padding: 12px; border-radius: 12px; border: 1px solid #E4E4E7; background: #FFFFFF; transition: all .2s ease; }
.pp-op.is-voto { border-color: #6366F1; box-shadow: 0 0 0 3px rgba(99, 102, 241, .15), 0 10px 24px -14px rgba(79, 70, 229, .6); }
.pp-op-top { display: flex; justify-content: space-between; align-items: center; gap: 4px; min-height: 20px; }
.pp-op-top > span { font-size: .78rem; font-weight: 700; color: #52525B; letter-spacing: .02em; }
.pp-op-top em { font-style: normal; font-size: .6rem; font-weight: 800; padding: 2px 6px; border-radius: 999px; margin-left: 3px; }
.pp-op-top em.is-voto { background: #EEF2FF; color: #4338CA; } .pp-op-top em.is-fav { background: #FEF3C7; color: #92400E; }
.pp-op strong { display: block; margin: 6px 0 6px; font-size: 1.9rem; line-height: 1; font-weight: 800; color: #18181B;
  font-variant-numeric: tabular-nums; letter-spacing: -.03em; }
.pp-op.is-fav strong { color: #4F46E5; }
.pp-op-bar { height: 6px; border-radius: 999px; background: #F4F4F5; overflow: hidden; }
.pp-op-bar i { display: block; height: 100%; border-radius: 999px; background: linear-gradient(90deg, #6366F1, #8B5CF6); }
.pp-op small { display: block; margin-top: 8px; color: #71717A; font-size: .72rem; }
.pp-op small b { color: #18181B; }
.pp-sec { position: relative; margin-top: 14px; padding: 12px; border-radius: 12px; border: 1px solid #E4E4E7; background: #FAFAFA; }
.pp-sec h5 { margin: 0 0 8px !important; padding: 0 !important; font-size: .74rem !important; font-weight: 700 !important;
  letter-spacing: .05em; text-transform: uppercase; color: #71717A !important; }
.pp-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.pp-chip { display: inline-flex; align-items: center; gap: 6px; padding: 5px 10px; border-radius: 8px; background: #FFFFFF;
  border: 1px solid #E4E4E7; font-size: .78rem; color: #52525B; font-variant-numeric: tabular-nums; }
.pp-chip b { color: #18181B; }
.pp-mk { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 10px; }
.pp-mk > div { display: flex; flex-direction: column; gap: 2px; }
.pp-mk span { color: #71717A; font-size: .74rem; } .pp-mk b { color: #18181B; font-size: 1.15rem; font-variant-numeric: tabular-nums; }
.pp-blur { filter: blur(4px); user-select: none; }
.pp-lock h5 { padding-right: 64px !important; }   /* el título no queda bajo la etiqueta «✦ Pro» */
.pp-lock-tag { position: absolute; right: 12px; top: 10px; padding: 2px 8px; border-radius: 999px; font-size: .66rem; font-weight: 800;
  background: linear-gradient(135deg, #F8E7AE, #E7BE62 45%, #B98A32); color: #241A06; }
.pp-fuente { margin-top: 12px; color: #71717A; font-size: .74rem; line-height: 1.45; }
.pp-pie { margin-top: 6px; color: #A1A1AA; font-size: .68rem; text-align: center; }
[class*="st-key-pp_pro"] button { background: linear-gradient(135deg, #1D1912, #0B0A08) !important; color: #F3DC97 !important;
  -webkit-text-fill-color: #F3DC97 !important; border: 1px solid rgba(231, 190, 98, .6) !important; font-weight: 700 !important; }
[class*="st-key-pp_pro"] button :is(p, span, div) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
@media (max-width: 640px) {
  .pp-ops.n3 { gap: 6px; } .pp-op { padding: 10px 8px; } .pp-op strong { font-size: 1.45rem; }
  .pp-op-top { flex-direction: column; align-items: flex-start; } .pp-op-top em { margin: 2px 0 0; }
  .pp-op small { font-size: .64rem; }
  .pp-mid strong { font-size: 1.35rem; } .pp-eq img { width: 38px; height: 38px; }
}
</style>
"""
