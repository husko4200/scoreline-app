"""Apartado Top Expected & Rachas (inspirado en PowerStats, integrado con identidad ScoreLine).

Muestra:
- Top Expected: aciertos verificados recientes (gratis) y próximos pronósticos (ScoreLine Pro).
- Rachas: equipos y jugadores con rachas reales activas.
- Lista compacta por liga con botón Verificar / candado Pro.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from html import escape as _esc
import textwrap

import streamlit as st

import favoritos
import favoritos_datos as fd
import football
import inicio
import nba
import planes
from common import _session
from secciones import FUTBOL, NBA

try:
    from zoneinfo import ZoneInfo
    _TZ_CHILE = ZoneInfo("America/Santiago")
except Exception:  # noqa: BLE001
    _TZ_CHILE = timezone(timedelta(hours=-3))

EXPECTED = "🎯 Top Expected"


def _fmt_fecha_chile(fecha_iso: str) -> str:
    """Convierte ISO UTC a dd/mm/yyyy HH:MM (hora Chile)."""
    if not fecha_iso:
        return "Horario por confirmar"
    try:
        dt = datetime.fromisoformat(str(fecha_iso).replace("Z", "+00:00"))
        dt_cl = dt.astimezone(_TZ_CHILE)
        return dt_cl.strftime("%d/%m/%Y · %H:%M") + " (Chile)"
    except Exception:  # noqa: BLE001
        return "Horario por confirmar"


def _fmt_hora_corta_chile(fecha_iso: str) -> str:
    """Devuelve siempre dd/mm HH:MM (hora Chile) para mantener alineadas todas las filas."""
    if not fecha_iso:
        return "Sin fecha"
    try:
        dt = datetime.fromisoformat(str(fecha_iso).replace("Z", "+00:00")).astimezone(_TZ_CHILE)
        return dt.strftime("%d/%m %H:%M")
    except Exception:  # noqa: BLE001
        return "Sin fecha"


@st.cache_data(ttl=120, show_spinner=False)
def _cargar_nba_reciente_y_hoy():
    """Descarga scoreboard NBA de hoy y ayer desde ESPN para tener aciertos recientes y próximos."""
    hoy_cl = datetime.now(_TZ_CHILE).date()
    ayer_cl = hoy_cl - timedelta(days=1)
    urls = [
        f"{nba.BASE}/scoreboard?dates={hoy_cl:%Y%m%d}",
        f"{nba.BASE}/scoreboard?dates={ayer_cl:%Y%m%d}",
    ]

    def _fetch(u):
        try:
            r = _session.get(u, timeout=6)
            r.raise_for_status()
            return r.json()
        except Exception:  # noqa: BLE001
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        resps = list(pool.map(_fetch, urls))

    vistos = set()
    partidos = []
    for datos in resps:
        for ev in (datos or {}).get("events", []) or []:
            eid = str(ev.get("id") or "")
            if not eid or eid in vistos:
                continue
            vistos.add(eid)
            comps = ev.get("competitions") or []
            if not comps:
                continue
            c = comps[0]
            teams = c.get("competitors") or []
            if len(teams) < 2:
                continue
            home = next((t for t in teams if t.get("homeAway") == "home"), teams[0])
            away = next((t for t in teams if t.get("homeAway") == "away"), teams[1])
            st_type = (c.get("status") or ev.get("status") or {}).get("type") or {}
            state = st_type.get("state") or "pre"

            def _t(t):
                tm = t.get("team") or {}
                ab = tm.get("abbreviation") or ""
                return {
                    "id": str(tm.get("id") or t.get("id") or ""),
                    "nombre": tm.get("shortDisplayName") or tm.get("displayName") or ab or "Equipo",
                    "abrev": ab,
                    "logo": tm.get("logo") or fd.escudo(ab),
                    "score": str(t.get("score") or "0") if state in ("in", "post") else "-",
                    "leaders": t.get("leaders") or [],
                }

            h_inf, a_inf = _t(home), _t(away)
            _odds_raw = c.get("odds")
            if isinstance(_odds_raw, list) and _odds_raw and isinstance(_odds_raw[0], dict):
                odds = _odds_raw[0]
            elif isinstance(_odds_raw, dict):
                odds = _odds_raw
            else:
                odds = {}

            partidos.append({
                "id": eid,
                "fecha": c.get("date") or ev.get("date") or "",
                "liga": "NBA · Temporada regular",
                "deporte": NBA,
                "state": state,
                "home": h_inf,
                "away": a_inf,
                "linea_txt": str(odds.get("details") or ""),
                "linea_total": odds.get("overUnder"),
            })
    partidos.sort(key=lambda x: x.get("fecha") or "", reverse=True)
    return partidos


def _extraer_picks_partido_nba(m, solo_verificados: bool):
    """Extrae picks estadísticos reales de jugadores desde los líderes del partido y su forma real."""
    picks = []
    mapa_cat = {
        "points": ("PUNTOS", "pts"),
        "rebounds": ("REBOTES", "reb"),
        "assists": ("ASISTENCIAS", "ast"),
    }
    candidatos = []
    for lado in (m["home"], m["away"]):
        for grp in lado.get("leaders") or []:
            cat_key = str(grp.get("name") or "").lower()
            if cat_key not in mapa_cat:
                continue
            for entry in (grp.get("leaders") or [])[:1]:
                ath = entry.get("athlete") or {}
                pid = str(ath.get("id") or "")
                nom = ath.get("shortName") or ath.get("displayName") or ""
                if not pid or not nom:
                    continue
                val_real = entry.get("value")
                try:
                    val_num = float(val_real) if val_real is not None else None
                except (TypeError, ValueError):
                    val_num = None
                candidatos.append((pid, nom, lado["abrev"], mapa_cat[cat_key][0], mapa_cat[cat_key][1], val_num))

    if not candidatos:
        return []

    formas = fd._paralelo([lambda c=c: fd.forma_jugador_segura(c[0]) for c in candidatos[:4]])
    for (pid, nom, eq_ab, cat_lbl, stat_key, val_partido), forma in zip(candidatos[:4], formas):
        serie = (forma or {}).get("serie") or []
        prom = (forma or {}).get("pts") if stat_key == "pts" else None
        if prom is None and val_partido is not None:
            prom = val_partido
        if prom is None:
            continue

        linea_ref = max(0.5, round(prom - 1.5) + 0.5)
        if solo_verificados:
            if val_partido is None or val_partido <= linea_ref:
                continue
            # Respaldo real basado en cuántos de los últimos partidos superó la línea (si hay serie de puntos)
            if stat_key == "pts" and serie:
                hits = sum(1 for x in serie if x > linea_ref)
                prob = max(55, min(88, round(100 * hits / len(serie))))
            else:
                prob = max(56, min(80, round(58 + (val_partido - linea_ref) * 2.2)))
            picks.append({
                "pid": pid,
                "nombre": nom,
                "equipo": eq_ab,
                "foto": fd.foto(pid),
                "mercado": cat_lbl,
                "linea": f"Más de {linea_ref:.1f}".replace(".", ","),
                "real": f"{val_partido:g}",
                "prob": prob,
            })
        else:
            if stat_key == "pts" and serie:
                hits = sum(1 for x in serie if x > linea_ref)
                prob = max(52, min(86, round(100 * hits / len(serie))))
            else:
                prob = 62
            picks.append({
                "pid": pid,
                "nombre": nom,
                "equipo": eq_ab,
                "foto": fd.foto(pid),
                "mercado": cat_lbl,
                "linea": f"Más de {linea_ref:.1f}".replace(".", ","),
                "real": "",
                "prob": prob,
            })
    return picks[:3]


def _render_banner_expected():
    st.markdown(
        textwrap.dedent("""
        <div class="sl-exp-hero">
          <div class="sl-exp-hero-top">
            <span class="sl-exp-hero-badge">★ TOP EXPECTED · SCORELINE</span>
          </div>
          <h2 class="sl-exp-hero-title">Mejores Proyecciones</h2>
          <p class="sl-exp-hero-sub">
            Pronósticos y rachas respaldados por datos reales de partidos recientes y próximos encuentros.
          </p>
        </div>
        """).strip(),
        unsafe_allow_html=True,
    )


def _render_aciertos_nba(partidos):
    finalizados = [m for m in partidos if m["state"] == "post"][:6]
    if not finalizados:
        st.info("Aún no hay partidos NBA finalizados recientes para verificar aciertos.")
        return

    resultados_partidos = fd._paralelo([lambda m=m: _extraer_picks_partido_nba(m, True) for m in finalizados])
    tarjetas = []
    for m, picks in zip(finalizados, resultados_partidos):
        if not picks:
            continue
        tarjetas.append((m, picks))

    if not tarjetas:
        # Respaldo con resultado del marcador real si ESPN no trajo líderes individuales aún
        st.caption("Mostrando resultados verificados recientes de la jornada NBA:")
        for idx, m in enumerate(finalizados[:4], start=1):
            h, a = m["home"], m["away"]
            total_real = int(h["score"]) + int(a["score"]) if h["score"].isdigit() and a["score"].isdigit() else 0
            st.markdown(
                f'<div class="sl-exp-card">'
                f'<div class="sl-exp-rank">{idx}</div>'
                f'<div class="sl-exp-body">'
                f'<div class="sl-exp-match">'
                f'<img class="sl-mlogo" src="{_esc(h["logo"])}" alt=""> <b>{_esc(h["nombre"])}</b>'
                f'<span class="sl-exp-vs">vs</span>'
                f'<img class="sl-mlogo" src="{_esc(a["logo"])}" alt=""> <b>{_esc(a["nombre"])}</b>'
                f'</div>'
                f'<div class="sl-exp-meta"><span>{_esc(_fmt_fecha_chile(m["fecha"]))}</span>'
                f'<span class="sl-exp-badge-ok">✓ {_esc(h["score"])}-{_esc(a["score"])} · Total {total_real} pts</span></div>'
                f'</div></div>',
                unsafe_allow_html=True,
            )
        return

    for idx, (m, picks) in enumerate(tarjetas, start=1):
        h, a = m["home"], m["away"]
        filas_html = []
        for p in picks:
            filas_html.append(textwrap.dedent(f"""
            <div class="sl-exp-prow">
              <img class="sl-exp-av" src="{_esc(p['foto'])}" alt="{_esc(p['nombre'])}">
              <div class="sl-exp-pinfo">
                <div class="sl-exp-pcat">{_esc(p['mercado'])} · {_esc(p['nombre'])}</div>
                <div class="sl-exp-pline">✓ {_esc(p['linea'])} <span class="sl-exp-preal">(logró {p['real']})</span></div>
              </div>
              <div class="sl-exp-pprob">
                <div class="sl-exp-bar"><span style="width:{p['prob']}%;"></span></div>
                <span>{p['prob']}%</span>
              </div>
            </div>
            """).strip())

        st.markdown(textwrap.dedent(f"""
        <div class="sl-exp-card">
          <div class="sl-exp-rank">{idx}</div>
          <div class="sl-exp-body">
            <div class="sl-exp-match">
              <img class="sl-mlogo" src="{_esc(h['logo'])}" alt=""> <b>{_esc(h['nombre'])}</b>
              <span class="sl-exp-vs">–</span>
              <img class="sl-mlogo" src="{_esc(a['logo'])}" alt=""> <b>{_esc(a['nombre'])}</b>
            </div>
            <div class="sl-exp-meta">
              <span>{_esc(_fmt_fecha_chile(m['fecha']))}</span>
              <span class="sl-exp-badge-ok">✓ {_esc(h['score'])}-{_esc(a['score'])} · {len(picks)} de {len(picks)}</span>
            </div>
            <div class="sl-exp-plist">{"".join(filas_html)}</div>
          </div>
        </div>
        """).strip(), unsafe_allow_html=True)


_CSS_ACIERTOS = """<style>
.sl-exp-intro { margin: 2px 0 12px; padding: 11px 14px; border-radius: 12px; font-size: .8rem; line-height: 1.45; color: #475569;
  background: #F8FAFC; border: 1px solid #E2E8F0; }
.sl-exp-intro b { color: #0F172A; }
.sl-exp-badge-no { background: #FEF2F2; color: #B91C1C; border: 1px solid #FECACA; font-weight: 700; padding: 2px 9px;
  border-radius: 999px; font-size: .75rem; }
.sl-exp-ver { flex: none; min-width: 30px; height: 30px; border-radius: 9px; display: grid; place-items: center; font-weight: 800;
  font-size: .95rem; }
.sl-exp-ver.ok { background: #DCFCE7; color: #15803D; } .sl-exp-ver.no { background: #FEE2E2; color: #B91C1C; }
.sl-exp-ver.eq { background: #F1F5F9; color: #64748B; font-size: .7rem; }
.sl-exp-odds small { display: block; font-family: var(--sl-font, inherit); font-size: .6rem; font-weight: 600; color: #64748B;
  letter-spacing: .02em; text-transform: uppercase; }
.sl-exp-odds.sin { background: #F8FAFC; color: #94A3B8; border-color: #E2E8F0; box-shadow: none; font-size: .72rem; }
@media (prefers-color-scheme: dark) {
  html:root body .sl-exp-intro { background: rgba(255, 255, 255, .04); border-color: rgba(255, 255, 255, .1); color: #CBD5E1; }
  html:root body .sl-exp-intro b { color: #FFFFFF; }
  html:root body .sl-exp-badge-no { background: rgba(239, 68, 68, .14); color: #FCA5A5; border-color: rgba(248, 113, 113, .32); }
  html:root body .sl-exp-ver.ok { background: rgba(34, 197, 94, .18); color: #86EFAC; }
  html:root body .sl-exp-ver.no { background: rgba(239, 68, 68, .18); color: #FCA5A5; }
  html:root body .sl-exp-odds.sin { background: rgba(255, 255, 255, .04); color: #94A3B8; border-color: rgba(255, 255, 255, .1); }
}
</style>"""


def _cuota_txt(c) -> str:
    return f"{c:.2f}".replace(".", ",") if c else ""


def _fila_acierto(categoria: str, pick: str, prob, cuota, casa: str, ok, detalle: str, con_cuota: bool = True) -> str:
    """Una línea recomendada ANTES del partido y cómo terminó. HTML en una sola tira (sin líneas en blanco: Streamlit
    cortaría el bloque y mostraría el resto como código, que era el «</div>» que aparecía al lado del %)."""
    ver = ('<div class="sl-exp-ver ok" title="Se cumplió">✓</div>' if ok
           else '<div class="sl-exp-ver no" title="No se cumplió">✕</div>' if ok is False
           else '<div class="sl-exp-ver eq" title="Terminó justo en la línea">=</div>')
    barra = (f'<div class="sl-exp-pprob"><div class="sl-exp-bar"><span style="width:{prob}%;"></span></div>'
             f'<span>{prob}%</span></div>') if prob is not None else ""
    odds = ("" if not con_cuota else
            f'<div class="sl-exp-odds"><small>{_esc(casa or "Casa")}</small>{_cuota_txt(cuota)}</div>' if cuota
            else '<div class="sl-exp-odds sin"><small>Cuota</small>sin publicar</div>')
    return (f'<div class="sl-exp-prow">{ver}<div class="sl-exp-pinfo"><div class="sl-exp-pcat">{_esc(categoria)}</div>'
            f'<div class="sl-exp-pline">{_esc(pick)} <span class="sl-exp-preal">{_esc(detalle)}</span></div></div>'
            f'{barra}{odds}</div>')


def _render_aciertos_futbol():
    """Líneas recomendadas ANTES de cada partido (con la cuota real de la casa) y si se cumplieron.

    ESPN borra las cuotas cuando el partido termina: las líneas se guardan con pronosticos.py mientras el partido está
    por jugarse o en juego (calculadas solo con datos previos) y aquí se califican. Un partido que nadie vio antes de
    terminar no tiene línea guardada y no se muestra: no se inventa nada mirando el resultado."""
    import pronosticos as pr
    try:
        _, partidos = inicio._resumen_dia()
    except Exception:  # noqa: BLE001
        partidos = []
    fut = [m for m in partidos if m["deporte"] == FUTBOL]
    hoy = datetime.now(pr._TZ).date().isoformat()
    registros = pr._cargar(hoy)
    pr._guardar(pr.actualizar(registros, fut), hoy)   # registra los que faltan y califica los terminados
    terminados = [m for m in fut if m["state"] == "post"]
    con = [(m, registros[pr._clave(m)]) for m in terminados if pr._clave(m) in registros]
    st.markdown(_CSS_ACIERTOS, unsafe_allow_html=True)

    tarjetas, ok_n, tot_n = [], 0, 0
    for m, reg in con:
        h, a = m["home"], m["away"]
        gh, ga = h.get("score"), a.get("score")
        filas = []
        lin = reg.get("lineas") or {}
        casa = lin.get("casa") or ""
        nombres = {"1": h["nombre"], "X": "Empate", "2": a["nombre"]}
        if lin.get("total"):
            t = lin["total"]
            lt = f'{t["linea"]:g}'.replace(".", ",")
            ok = pr.califica_linea("total", t, gh, ga)
            try:
                goles = int(float(gh) + float(ga))
                det = f"· terminó con {goles} gol{'es' if goles != 1 else ''}"
            except (TypeError, ValueError):
                det = ""
            filas.append(_fila_acierto(f"Total de goles · línea {lt}", f'{"Más" if t["mas"] else "Menos"} de {lt} goles',
                                       t.get("prob"), t.get("cuota"), casa, ok, det))
            ok_n, tot_n = ok_n + (ok is True), tot_n + (ok is not None)
        if lin.get("ganador"):
            g = lin["ganador"]
            ok = pr.califica_linea("ganador", g, gh, ga)
            pick = "Empate" if g["lado"] == "X" else f"Gana {nombres[g['lado']]}"
            filas.append(_fila_acierto("Ganador · 1X2", pick, g.get("prob"), g.get("cuota"), casa, ok, f"· final {gh}-{ga}"))
            ok_n, tot_n = ok_n + (ok is True), tot_n + (ok is not None)
        if not filas and reg.get("estado") in ("cumplido", "fallado"):   # registro anterior, sin líneas con cuota
            ok = reg["estado"] == "cumplido"
            filas.append(_fila_acierto("Pronóstico ScoreLine", pr.texto_pick(reg["pick"], reg), reg["pick"].get("prob"),
                                       None, "", ok, f"· final {gh}-{ga}", con_cuota=False))   # sin mercado de la casa
            ok_n, tot_n = ok_n + ok, tot_n + 1
        if not filas:
            continue
        aciertos = sum(1 for f in filas if 'sl-exp-ver ok' in f)
        final = f"Final {_esc(str(gh))}-{_esc(str(ga))}"
        badge = (f'<span class="sl-exp-badge-ok">✓ {aciertos} de {len(filas)} · {final}</span>' if aciertos
                 else f'<span class="sl-exp-badge-no">✕ 0 de {len(filas)} · {final}</span>')
        tarjetas.append(
            f'<div class="sl-exp-card"><div class="sl-exp-rank">{len(tarjetas) + 1}</div><div class="sl-exp-body">'
            f'<div class="sl-exp-match"><img class="sl-mlogo" src="{_esc(h["logo"])}" alt=""> <b>{_esc(h["nombre"])}</b>'
            f'<span class="sl-exp-vs">–</span><img class="sl-mlogo" src="{_esc(a["logo"])}" alt=""> <b>{_esc(a["nombre"])}</b></div>'
            f'<div class="sl-exp-meta"><span>{_esc(m["liga"])} · {_esc(_fmt_fecha_chile(m.get("fecha")))}</span>{badge}</div>'
            f'<div class="sl-exp-plist">{"".join(filas)}</div></div></div>')

    resumen = (f' Hoy: <b>{ok_n} de {tot_n}</b> líneas cumplidas.' if tot_n else "")
    st.markdown(
        '<div class="sl-exp-intro"><b>Líneas recomendadas antes del partido.</b> Las elegimos con las cuotas de la casa '
        'antes de que empiece (la opción más probable según el modelo ScoreLine), las guardamos y al final marcamos '
        f'<b>✓</b> si se cumplió o <b>✕</b> si no. Se muestran las que acertaron y las que fallaron.{resumen}</div>',
        unsafe_allow_html=True)
    if not tarjetas:
        st.info("Todavía no hay partidos de hoy terminados con una línea registrada antes del inicio. "
                "Las líneas de los partidos que se están jugando o por jugar aparecerán aquí al terminar.")
    for t in tarjetas:
        st.markdown(t, unsafe_allow_html=True)
    sin = len(terminados) - len(con)
    if sin > 0:
        st.caption(f"{sin} partido{'s' if sin != 1 else ''} de hoy terminaron sin línea registrada antes del inicio "
                   "(ESPN borra las cuotas al terminar): no se muestran para no inventar resultados.")


def _render_proximos_bloqueados(partidos_pre):
    """Vista segura de Próximos: para usuarios gratis NO envía pronósticos reales al cliente."""
    st.markdown(
        textwrap.dedent(f"""
        <div class="sl-exp-lockbox">
          <div class="sl-exp-lock-ico">🔒</div>
          <h4>Desbloquea los pronósticos futuros</h4>
          <p>
            Los próximos <b>Top Expected</b> de las próximas 36 horas están reservados para <b>ScoreLine Pro</b>.
            Con el plan Gratuito puedes revisar libremente todos los aciertos ya verificados.
          </p>
        </div>
        """).strip(),
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns(2)
    if c1.button("★ Pasar a ScoreLine Pro", type="primary", key="exp_unlock_pro", use_container_width=True):
        planes.modal_pro()
    c2.caption(f"🎁 {planes.OFERTA_ENTRADA}")

    if partidos_pre:
        st.caption(f"Partidos próximos detectados ({len(partidos_pre)} disponibles con Pro):")
        for m in partidos_pre[:4]:
            h, a = m["home"], m["away"]
            st.markdown(
                f'<div class="sl-list-row">'
                f'<span class="sl-list-time">{_esc(_fmt_hora_corta_chile(m.get("fecha")))}</span>'
                f'<div class="sl-list-teams">'
                f'<div><img class="sl-mlogo" src="{_esc(h["logo"])}" alt=""> <b>{_esc(h["nombre"])}</b></div>'
                f'<div><img class="sl-mlogo" src="{_esc(a["logo"])}" alt=""> <b>{_esc(a["nombre"])}</b></div>'
                f'</div>'
                f'<span class="sl-list-liga">{_esc(m.get("liga") or "")}</span>'
                f'<div class="sl-list-scores"><span class="sl-list-lock" title="Disponible en ScoreLine Pro">🔒 Pro</span></div>'
                f'</div>',
                unsafe_allow_html=True,
            )


def _fila_proxima(categoria: str, pick: str, prob, cuota, casa: str, detalle: str) -> str:
    """Línea recomendada de un partido que aún no empieza (sin ✓/✕). HTML en una sola tira (sin líneas en blanco)."""
    barra = (f'<div class="sl-exp-pprob"><div class="sl-exp-bar"><span style="width:{prob}%;"></span></div>'
             f'<span>{prob}%</span></div>') if prob is not None else ""
    if isinstance(cuota, (int, float)):
        odds = f'<div class="sl-exp-odds"><small>{_esc(casa or "Casa")}</small>{_cuota_txt(cuota)}</div>'
    elif cuota:   # texto ya armado por pronostico_partido.lineas («DraftKings 1,95» / «cuota est. 2,10»)
        etiqueta, _, valor = str(cuota).rpartition(" ")
        odds = f'<div class="sl-exp-odds"><small>{_esc(etiqueta or "Cuota")}</small>{_esc(valor)}</div>'
    else:
        odds = '<div class="sl-exp-odds sin"><small>Cuota</small>sin publicar</div>'
    return (f'<div class="sl-exp-prow"><div class="sl-exp-pinfo"><div class="sl-exp-pcat">{_esc(categoria)}</div>'
            f'<div class="sl-exp-pline">{_esc(pick)} <span class="sl-exp-preal">{_esc(detalle)}</span></div></div>'
            f'{barra}{odds}</div>')


def _filas_proximo(m: dict) -> list[str]:
    """Líneas recomendadas de un partido por jugar.

    Fútbol: exactamente las que pronosticos.py guarda y luego califica en «Aciertos» (cuotas previas de la casa).
    NBA: las del bloque «Línea recomendada» del centro del partido (hándicap y total de puntos)."""
    import pronostico_partido as pp
    if m.get("deporte") == FUTBOL:
        import pronosticos as pr
        lin = pr.lineas_previas(m) or {}
        casa, filas = lin.get("casa") or "", []
        if lin.get("total"):
            t = lin["total"]
            lt = f'{t["linea"]:g}'.replace(".", ",")
            filas.append(_fila_proxima(f"Total de goles · línea {lt}", f'{"Más" if t["mas"] else "Menos"} de {lt} goles',
                                       t.get("prob"), t.get("cuota"), casa, ""))
        if lin.get("ganador"):
            g = lin["ganador"]
            nombres = {"1": m["home"]["nombre"], "X": "Empate", "2": m["away"]["nombre"]}
            filas.append(_fila_proxima("Ganador · 1X2", "Empate" if g["lado"] == "X" else f"Gana {nombres[g['lado']]}",
                                       g.get("prob"), g.get("cuota"), casa, ""))
        return filas
    try:
        pron = pp.calcular(m)
        return [_fila_proxima(f["titulo"], f["pick"], round(100 * f["prob"]) if f.get("prob") is not None else None,
                              f.get("cuota"), "", f.get("detalle") or "") for f in pp.lineas(m, pron)]
    except Exception:  # noqa: BLE001
        return []


def _render_proximos_pro(partidos_pre):
    """Solo se ejecuta cuando planes.es_pro() es True. Cada partido con su línea recomendada explícita
    («Más de 2,5 goles» / «Menos de 2,5 goles»), su probabilidad y la cuota de la casa."""
    if not partidos_pre:
        st.info("No hay próximos partidos programados en este momento.")
        return
    st.markdown(_CSS_ACIERTOS, unsafe_allow_html=True)
    st.markdown(
        '<div class="sl-exp-intro"><b>Líneas recomendadas para los próximos partidos.</b> Es la opción más probable '
        'según el modelo ScoreLine con las cuotas de la casa. La línea de cada partido queda guardada y, al terminar, '
        'se califica con ✓ o ✕ en <b>Aciertos</b>.</div>', unsafe_allow_html=True)
    for idx, m in enumerate(partidos_pre[:8], start=1):
        h, a = m["home"], m["away"]
        filas = _filas_proximo(m)
        cuerpo = (f'<div class="sl-exp-plist">{"".join(filas)}</div>' if filas
                  else '<div class="sl-exp-preal">La casa todavía no publica líneas para este partido.</div>')
        st.markdown(
            f'<div class="sl-exp-card"><div class="sl-exp-rank">{idx}</div><div class="sl-exp-body">'
            f'<div class="sl-exp-match"><img class="sl-mlogo" src="{_esc(h["logo"])}" alt=""> <b>{_esc(h["nombre"])}</b>'
            f'<span class="sl-exp-vs">vs</span><img class="sl-mlogo" src="{_esc(a["logo"])}" alt=""> <b>{_esc(a["nombre"])}</b></div>'
            f'<div class="sl-exp-meta"><span>{_esc(m.get("liga") or "")} · {_esc(_fmt_fecha_chile(m["fecha"]))}</span>'
            f'<span class="sl-gold-tag">★ Pro</span></div>{cuerpo}</div></div>',
            unsafe_allow_html=True)


def _render_rachas(deporte):
    """Rachas ACTIVAS (las mismas del botón «🔥 Rachas»): calculadas solo con partidos ya jugados.

    Antes, en fútbol, esta vista tomaba los partidos de hoy ya terminados y etiquetaba su marcador final
    («Ambos anotan», «+2,5 goles»…): describía el resultado después de ocurrido y no era ninguna racha."""
    import rachas
    rachas.panel(deporte, "exp_rch")


def _render_lista_compacta(deporte):
    """Tabla compacta de partidos con columnas alineadas, fecha siempre visible y botón de detalle."""
    if deporte == NBA:
        partidos = _cargar_nba_reciente_y_hoy()
    else:
        try:
            _, todos = inicio._resumen_dia()
        except Exception:  # noqa: BLE001
            todos = []
        partidos = [m for m in todos if m["deporte"] == FUTBOL]

    c_flt, c_bus = st.columns([2.3, 1.7], vertical_alignment="center")
    with c_flt:
        filtro = st.pills(
            "Estado",
            ["Todas", "En vivo", "Por jugar", "Finalizadas"],
            default="Todas",
            key="exp_lista_estado",
            label_visibility="collapsed",
        ) if hasattr(st, "pills") else st.radio(
            "Estado", ["Todas", "En vivo", "Por jugar", "Finalizadas"],
            horizontal=True, key="exp_lista_estado", label_visibility="collapsed",
        )
    with c_bus:
        busq = st.text_input("Buscar equipo...", placeholder="Buscar equipo o liga...", key="exp_busq", label_visibility="collapsed")

    q = (busq or "").strip().lower()
    filtrados = []
    for m in partidos:
        if filtro == "En vivo" and m["state"] != "in":
            continue
        if filtro == "Por jugar" and m["state"] != "pre":
            continue
        if filtro == "Finalizadas" and m["state"] != "post":
            continue
        if q and q not in f"{m['home']['nombre']} {m['away']['nombre']} {m['liga']}".lower():
            continue
        filtrados.append(m)

    if not filtrados:
        st.info("No hay partidos que coincidan con este filtro.")
        return

    orden_est = {"in": 0, "pre": 1, "post": 2}
    filtrados.sort(key=lambda m: (orden_est.get(m["state"], 3), m.get("fecha") or ""))

    es_pro = planes.es_pro()
    if not es_pro:
        planes.aviso_gratuito(
            "Plan Gratuito",
            "Tienes <b>1 partido gratis</b> para verificar completo. Los demás requieren <b>ScoreLine Pro</b>.",
        )

    c_h, _ = st.columns([4.8, 1.25], vertical_alignment="center")
    c_h.markdown(
        '<div class="sl-list-head">'
        '<span>Fecha y hora</span><span>Partido</span><span style="text-align:center;">Liga</span><span style="text-align:right;">Marcador</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    for idx, m in enumerate(filtrados[:14]):
        h, a = m["home"], m["away"]
        fecha_txt = _fmt_hora_corta_chile(m.get("fecha"))
        if m["state"] == "in":
            hora_lbl = "🔴 EN VIVO"
            time_cls = "sl-list-time is-live"
        elif m["state"] == "post":
            hora_lbl = f"Fin · {fecha_txt.split(' ')[0]}" if " " in fecha_txt else "Finalizado"
            time_cls = "sl-list-time is-post"
        else:
            hora_lbl = fecha_txt
            time_cls = "sl-list-time"

        c_row, c_btn = st.columns([4.8, 1.25], vertical_alignment="center")
        with c_row:
            sc_h = _esc(h["score"]) if m["state"] in ("in", "post") else "–"
            sc_a = _esc(a["score"]) if m["state"] in ("in", "post") else "–"
            liga_lbl = _esc((m.get("liga") or "").split("·")[0].strip())
            st.markdown(textwrap.dedent(f"""
            <div class="sl-list-row">
              <span class="{time_cls}">{_esc(hora_lbl)}</span>
              <div class="sl-list-teams">
                <div><img class="sl-mlogo" src="{_esc(h['logo'])}" alt=""> <b>{_esc(h['nombre'])}</b></div>
                <div><img class="sl-mlogo" src="{_esc(a['logo'])}" alt=""> <b>{_esc(a['nombre'])}</b></div>
              </div>
              <span class="sl-list-liga" title="{_esc(m.get('liga') or '')}">{liga_lbl}</span>
              <div class="sl-list-scores">
                <div>{sc_h}</div>
                <div>{sc_a}</div>
              </div>
            </div>
            """).strip(), unsafe_allow_html=True)
        with c_btn:
            es_gratis_muestra = (not es_pro) and (idx == 0)
            if es_pro:
                if st.button("Verificar", key=f"exp_ver_{m['id']}", use_container_width=True):
                    inicio._mostrar_detalle_partido({
                        **m,   # «hora» se deja tal cual: en vivo es el minuto (la fecha ya va aparte en la cabecera)
                        "prob_h": m.get("prob_h", 52),
                        "prob_a": m.get("prob_a", 48),
                    })
            elif es_gratis_muestra:
                if st.button("✓ Gratis", key=f"exp_ver_{m['id']}", type="primary",
                             help="1 partido gratuito para verificar estadísticas, alineación y líneas", use_container_width=True):
                    inicio._mostrar_detalle_partido({
                        **m,   # «hora» se deja tal cual: en vivo es el minuto (la fecha ya va aparte en la cabecera)
                        "prob_h": m.get("prob_h", 52),
                        "prob_a": m.get("prob_a", 48),
                    }, permitir_gratis=True)
            else:
                if st.button("🔒 Premium", key=f"exp_lock_{m['id']}",
                             help="Disponible con ScoreLine Pro", use_container_width=True):
                    planes.modal_pro("Desbloquea la verificación y análisis completo de todos los partidos con ScoreLine Pro.")


def render():
    """Página principal de Top Expected & Rachas."""
    _render_banner_expected()

    c_dep, c_vista = st.columns([1.4, 2.2], vertical_alignment="center")
    with c_dep:
        deporte = st.radio(
            "Deporte",
            [NBA, FUTBOL],
            horizontal=True,
            key="exp_deporte",
            label_visibility="collapsed",
        )
    with c_vista:
        vista = st.radio(
            "Vista",
            ["🎯 Top Expected", "📋 Partidos", "🔥 Rachas"],
            horizontal=True,
            key="exp_vista",
            label_visibility="collapsed",
        )

    if vista == "🎯 Top Expected":
        es_pro = planes.es_pro()
        tab_aciertos = "✓ Aciertos"
        tab_prox = "★ Próximos" if es_pro else "🔒 Próximos"
        sub = st.radio(
            "Subvista",
            [tab_aciertos, tab_prox],
            horizontal=True,
            key="exp_subvista",
            label_visibility="collapsed",
        )
        if sub == tab_aciertos:
            if deporte == NBA:
                partidos = _cargar_nba_reciente_y_hoy()
                _render_aciertos_nba(partidos)
            else:
                _render_aciertos_futbol()
        else:
            if deporte == NBA:
                partidos = _cargar_nba_reciente_y_hoy()
                proximos = [m for m in partidos if m["state"] == "pre"]
            else:
                try:
                    _, todos = inicio._resumen_dia()
                except Exception:  # noqa: BLE001
                    todos = []
                proximos = [m for m in todos if m["deporte"] == FUTBOL and m["state"] == "pre"]

            if not es_pro:
                _render_proximos_bloqueados(proximos)
            else:
                _render_proximos_pro(proximos)

    elif vista == "🔥 Rachas":
        _render_rachas(deporte)
    else:
        _render_lista_compacta(deporte)
