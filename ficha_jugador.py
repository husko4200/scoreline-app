"""Ficha profesional de jugador NBA para ScoreLine: biografía, carrera por temporada e historial de equipos.

Usa la API pública de ESPN (`common/v3/sports/basketball/nba/athletes/{id}`) con caché y fallbacks seguros.
"""
from __future__ import annotations

from html import escape as _esc
import requests
import streamlit as st

_BASE = "https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba/athletes"
_HDRS = {"User-Agent": "Mozilla/5.0 (ScoreLine/1.0)"}

_CSS = """
<style>
.sl-fj-wrap { font-family: var(--pl-font-sans, 'Inter', sans-serif); color: #0F172A; }
.sl-fj-hero {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
    padding: 16px 18px;
    margin-bottom: 12px;
    box-shadow: 0 4px 16px -6px rgba(15, 23, 42, 0.08);
}
.sl-fj-nat {
    font-size: 0.70rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #64748B;
    margin-bottom: 8px;
}
.sl-fj-top {
    display: flex;
    align-items: center;
    gap: 14px;
}
.sl-fj-foto {
    width: 74px;
    height: 74px;
    border-radius: 14px;
    object-fit: cover;
    object-position: 50% 12%;
    background: linear-gradient(135deg, #EEF2FF, #E2E8F0);
    border: 1px solid #CBD5E1;
    flex-shrink: 0;
}
.sl-fj-nom {
    font-size: 1.32rem;
    font-weight: 800;
    color: #0F172A;
    line-height: 1.15;
    letter-spacing: -0.02em;
    margin-bottom: 4px;
}
.sl-fj-meta {
    font-size: 0.80rem;
    color: #475569;
    line-height: 1.45;
}
.sl-fj-team {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid #F1F5F9;
}
.sl-fj-team-l {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 0.88rem;
    font-weight: 700;
    color: #0F172A;
}
.sl-fj-team-l img {
    width: 28px;
    height: 28px;
    object-fit: contain;
}
.sl-fj-pos {
    font-size: 0.78rem;
    font-weight: 600;
    color: #64748B;
    background: #F1F5F9;
    padding: 3px 10px;
    border-radius: 999px;
}
.sl-fj-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    overflow: hidden;
    box-shadow: 0 2px 12px -4px rgba(15, 23, 42, 0.06);
    margin-bottom: 12px;
}
.sl-fj-tbl {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.80rem;
}
.sl-fj-tbl th {
    background: #F8FAFC;
    color: #64748B;
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 8px 10px;
    text-align: center;
    border-bottom: 1px solid #E2E8F0;
}
.sl-fj-tbl th:first-child, .sl-fj-tbl th:nth-child(2) { text-align: left; }
.sl-fj-tbl td {
    padding: 9px 10px;
    border-bottom: 1px solid #F1F5F9;
    text-align: center;
    font-variant-numeric: tabular-nums;
    color: #334155;
}
.sl-fj-tbl td:first-child { text-align: left; font-weight: 700; color: #0F172A; white-space: nowrap; }
.sl-fj-tbl td:nth-child(2) { text-align: left; }
.sl-fj-tbl tr.is-tot td { background: #F8FAFC; font-weight: 700; color: #0F172A; }
.sl-fj-eq {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-weight: 700;
    color: #0F172A;
}
.sl-fj-eq img { width: 20px; height: 20px; object-fit: contain; }
.sl-fj-rat {
    display: inline-block;
    min-width: 32px;
    padding: 2px 6px;
    border-radius: 6px;
    font-weight: 800;
    font-size: 0.74rem;
    color: #FFFFFF;
    background: #16A34A;
}
.sl-fj-rat.mid { background: #EAB308; color: #0F172A; }
.sl-fj-rat.low { background: #94A3B8; }
.sl-fj-pts { font-weight: 800; color: #4F46E5 !important; }
.sl-fj-tr-row {
    display: grid;
    grid-template-columns: 58px 1fr 22px 1fr;
    align-items: center;
    gap: 8px;
    padding: 10px 14px;
    border-bottom: 1px solid #F1F5F9;
    font-size: 0.80rem;
}
.sl-fj-tr-yr { font-weight: 800; color: #0F172A; font-variant-numeric: tabular-nums; }
.sl-fj-tr-sub { font-size: 0.70rem; color: #64748B; font-weight: 500; }
.sl-fj-tr-arr { text-align: center; color: #94A3B8; font-weight: 700; }
@media (max-width: 640px) {
    .sl-fj-tbl th, .sl-fj-tbl td { padding: 7px 6px; font-size: 0.74rem; }
    .sl-fj-tr-row { grid-template-columns: 48px 1fr 16px 1fr; padding: 9px 10px; font-size: 0.74rem; }
}
</style>
"""


def _escudo_nba(abrev: str) -> str:
    ab = (abrev or "").strip().lower()
    if not ab:
        return ""
    return f"https://a.espncdn.com/i/teamlogos/nba/500/{ab}.png"


@st.cache_data(ttl=3600, show_spinner=False)
def _cargar_perfil_espn(pid: str) -> dict:
    """Descarga bio básica y estadísticas de carrera por temporada desde ESPN."""
    out: dict = {"bio": {}, "carrera": [], "totales": None}
    try:
        r = requests.get(f"{_BASE}/{pid}", headers=_HDRS, timeout=8)
        if r.ok:
            ath = (r.json() or {}).get("athlete") or {}
            tm = ath.get("team") or {}
            logos = tm.get("logos") or []
            out["bio"] = {
                "nombre": ath.get("displayName") or ath.get("fullName") or "",
                "edad": ath.get("age"),
                "altura": ath.get("displayHeight") or "",
                "peso": ath.get("displayWeight") or "",
                "pais": (ath.get("birthPlace") or {}).get("country") or "",
                "ciudad": (ath.get("birthPlace") or {}).get("city") or "",
                "pos": (ath.get("position") or {}).get("displayName") or (ath.get("position") or {}).get("abbreviation") or "",
                "dorsal": ath.get("jersey") or "",
                "equipo": tm.get("displayName") or "",
                "abrev": tm.get("abbreviation") or "",
                "logo": (logos[0].get("href") if logos else "") or _escudo_nba(tm.get("abbreviation") or ""),
                "foto": (ath.get("headshot") or {}).get("href") or f"https://a.espncdn.com/i/headshots/nba/players/full/{pid}.png",
                "draft": ath.get("displayDraft") or "",
            }
    except Exception:
        pass

    try:
        r2 = requests.get(f"{_BASE}/{pid}/stats", headers=_HDRS, timeout=8)
        if r2.ok:
            data = r2.json() or {}
            cats = data.get("categories") or []
            # Tomamos la categoría principal de promedios por partido ('averages')
            avg_cat = next((c for c in cats if str(c.get("name") or "").lower() == "averages"), None) or (cats[0] if cats else None)
            if avg_cat:
                names = [str(n).upper() for n in (avg_cat.get("names") or avg_cat.get("labels") or [])]
                idx = {k: names.index(k) for k in ("GP", "MIN", "PTS", "REB", "AST") if k in names}
                # Fallback por si ESPN usa etiquetas cortas
                if "GP" not in idx and "PJ" in names:
                    idx["GP"] = names.index("PJ")

                for st_row in reversed(avg_cat.get("statistics") or []):
                    seas = (st_row.get("season") or {}).get("displayName") or ""
                    tm = st_row.get("teamSlug") or ""
                    abrev = (st_row.get("teamAbbreviation") or tm.split("-")[0] or "").upper()
                    vals = st_row.get("stats") or []

                    def _g(k: str) -> str:
                        i = idx.get(k, -1)
                        return str(vals[i]) if 0 <= i < len(vals) else "—"

                    pts_f = _to_float(_g("PTS"))
                    reb_f = _to_float(_g("REB"))
                    ast_f = _to_float(_g("AST"))
                    rating = _calc_rating(pts_f, reb_f, ast_f)
                    out["carrera"].append({
                        "temporada": seas or "—",
                        "abrev": abrev,
                        "team_name": st_row.get("teamName") or abrev,
                        "gp": _g("GP"),
                        "min": _g("MIN"),
                        "pts": _g("PTS"),
                        "reb": _g("REB"),
                        "ast": _g("AST"),
                        "rating": rating,
                    })

                tot_vals = avg_cat.get("totals") or []
                if tot_vals:
                    def _gt(k: str) -> str:
                        i = idx.get(k, -1)
                        return str(tot_vals[i]) if 0 <= i < len(tot_vals) else "—"

                    out["totales"] = {
                        "gp": _gt("GP"),
                        "min": _gt("MIN"),
                        "pts": _gt("PTS"),
                        "reb": _gt("REB"),
                        "ast": _gt("AST"),
                        "rating": _calc_rating(_to_float(_gt("PTS")), _to_float(_gt("REB")), _to_float(_gt("AST"))),
                    }
    except Exception:
        pass

    return out


def _to_float(val: str) -> float | None:
    try:
        return float(str(val).replace(",", ".").strip())
    except Exception:
        return None


def _calc_rating(pts: float | None, reb: float | None, ast: float | None) -> float | None:
    """Nota de impacto ScoreLine (escala 5.0–9.9) basada en producción por partido."""
    if pts is None:
        return None
    score = 5.2 + (pts * 0.085) + ((reb or 0.0) * 0.065) + ((ast or 0.0) * 0.085)
    return round(min(9.9, max(5.0, score)), 1)


def _badge_rating(r: float | None) -> str:
    if r is None:
        return '<span class="sl-fj-rat low">—</span>'
    cls = "" if r >= 7.5 else (" mid" if r >= 6.4 else " low")
    return f'<span class="sl-fj-rat{cls}">{r:.1f}</span>'


def _traspasos_desde_carrera(carrera: list[dict], draft: str) -> list[dict]:
    """Reconstruye los cambios de equipo cronológicos a partir de la carrera por temporada."""
    if not carrera:
        return []
    # carrera viene de más reciente a más antigua → invertimos para orden cronológico
    crono = list(reversed(carrera))
    movs = []
    prev_abrev = ""
    prev_name = ""
    for row in crono:
        ab = row.get("abrev") or ""
        if not ab:
            continue
        if not prev_abrev:
            movs.append({
                "anio": str(row.get("temporada") or "")[:4],
                "de_abrev": "",
                "de_nom": draft or "Inicio en NBA",
                "a_abrev": ab,
                "a_nom": row.get("team_name") or ab,
                "tipo": "Debut / Draft",
            })
            prev_abrev, prev_name = ab, row.get("team_name") or ab
        elif ab != prev_abrev:
            movs.append({
                "anio": str(row.get("temporada") or "")[:4],
                "de_abrev": prev_abrev,
                "de_nom": prev_name,
                "a_abrev": ab,
                "a_nom": row.get("team_name") or ab,
                "tipo": "Cambio de equipo",
            })
            prev_abrev, prev_name = ab, row.get("team_name") or ab
    return list(reversed(movs))


def render(pid: str, nombre_fallback: str = "", equipo_fallback: str = ""):
    """Renderiza la ficha completa del jugador: encabezado bio + pestañas Carrera y Traspasos."""
    st.markdown(_CSS, unsafe_allow_html=True)
    with st.spinner("Cargando ficha y carrera del jugador…"):
        datos = _cargar_perfil_espn(str(pid))

    bio = datos.get("bio") or {}
    nom = bio.get("nombre") or nombre_fallback or "Jugador"
    pais = bio.get("pais") or "NBA"
    edad = f"Edad: {bio['edad']}" if bio.get("edad") else ""
    alt = f"Altura: {bio['altura']}" if bio.get("altura") else ""
    meta = " · ".join(x for x in (edad, alt, bio.get("peso")) if x)
    foto = bio.get("foto") or f"https://a.espncdn.com/i/headshots/nba/players/full/{pid}.png"
    eq_nom = bio.get("equipo") or equipo_fallback or "NBA"
    eq_logo = bio.get("logo") or _escudo_nba(bio.get("abrev") or equipo_fallback)
    pos = bio.get("pos") or ""

    logo_html = f'<img src="{_esc(eq_logo)}" alt="">' if eq_logo else ""
    pos_html = f'<span class="sl-fj-pos">{_esc(pos)}</span>' if pos else ""

    st.markdown(
        f'<div class="sl-fj-wrap">'
        f'  <div class="sl-fj-hero">'
        f'    <div class="sl-fj-nat">{_esc(pais)}</div>'
        f'    <div class="sl-fj-top">'
        f'      <img class="sl-fj-foto" src="{_esc(foto)}" alt="{_esc(nom)}" onerror="this.style.visibility=\'hidden\';">'
        f'      <div>'
        f'        <div class="sl-fj-nom">{_esc(nom)}</div>'
        f'        <div class="sl-fj-meta">{_esc(meta) if meta else "Perfil NBA oficial"}</div>'
        f'      </div>'
        f'    </div>'
        f'    <div class="sl-fj-team">'
        f'      <div class="sl-fj-team-l">{logo_html}<span>{_esc(eq_nom)}</span></div>'
        f'      {pos_html}'
        f'    </div>'
        f'  </div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    t_car, t_tr = st.tabs(["📊 Carrera", "🔁 Traspasos"])
    carrera = datos.get("carrera") or []
    totales = datos.get("totales")

    with t_car:
        if not carrera:
            st.info("No se encontraron estadísticas históricas de carrera en ESPN para este jugador.")
        else:
            filas_html = []
            if totales:
                filas_html.append(
                    f'<tr class="is-tot">'
                    f'<td>Total carrera</td><td>—</td>'
                    f'<td>{_badge_rating(totales.get("rating"))}</td>'
                    f'<td>{_esc(totales["gp"])}</td><td>{_esc(totales["min"])}</td>'
                    f'<td class="sl-fj-pts">{_esc(totales["pts"])}</td>'
                    f'<td>{_esc(totales["reb"])}</td><td>{_esc(totales["ast"])}</td>'
                    f'</tr>'
                )
            for row in carrera:
                ab = row["abrev"]
                esc = _escudo_nba(ab)
                eq_cell = (
                    f'<span class="sl-fj-eq">'
                    f'{f"<img src=\"{_esc(esc)}\" alt=\"\">" if esc else ""}'
                    f'<span>{_esc(ab or "—")}</span></span>'
                )
                filas_html.append(
                    f'<tr>'
                    f'<td>{_esc(row["temporada"])}</td>'
                    f'<td>{eq_cell}</td>'
                    f'<td>{_badge_rating(row.get("rating"))}</td>'
                    f'<td>{_esc(row["gp"])}</td><td>{_esc(row["min"])}</td>'
                    f'<td class="sl-fj-pts">{_esc(row["pts"])}</td>'
                    f'<td>{_esc(row["reb"])}</td><td>{_esc(row["ast"])}</td>'
                    f'</tr>'
                )
            st.markdown(
                f'<div class="sl-fj-card"><div style="overflow-x:auto;">'
                f'<table class="sl-fj-tbl">'
                f'<thead><tr><th>Temp.</th><th>Equipo</th><th>Val.</th><th>PJ</th><th>MIN</th><th>PTS</th><th>REB</th><th>AST</th></tr></thead>'
                f'<tbody>{"".join(filas_html)}</tbody>'
                f'</table></div></div>',
                unsafe_allow_html=True,
            )

    with t_tr:
        movs = _traspasos_desde_carrera(carrera, bio.get("draft") or "")
        if not movs:
            st.info("Sin cambios de equipo registrados.")
        else:
            filas_tr = []
            for mv in movs:
                esc_de = _escudo_nba(mv["de_abrev"])
                esc_a = _escudo_nba(mv["a_abrev"])
                de_html = (
                    f'<span class="sl-fj-eq">'
                    f'{f"<img src=\"{_esc(esc_de)}\" alt=\"\">" if esc_de else ""}'
                    f'<span>{_esc(mv["de_nom"])}</span></span>'
                )
                a_html = (
                    f'<span class="sl-fj-eq">'
                    f'{f"<img src=\"{_esc(esc_a)}\" alt=\"\">" if esc_a else ""}'
                    f'<span>{_esc(mv["a_nom"])}</span></span>'
                )
                filas_tr.append(
                    f'<div class="sl-fj-tr-row">'
                    f'  <div><div class="sl-fj-tr-yr">{_esc(mv["anio"])}</div><div class="sl-fj-tr-sub">{_esc(mv["tipo"])}</div></div>'
                    f'  <div>{de_html}</div>'
                    f'  <div class="sl-fj-tr-arr">&rarr;</div>'
                    f'  <div>{a_html}</div>'
                    f'</div>'
                )
            st.markdown(f'<div class="sl-fj-card">{"".join(filas_tr)}</div>', unsafe_allow_html=True)
