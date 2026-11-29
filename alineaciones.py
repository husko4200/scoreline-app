"""Componente visual de Alineaciones en cancha/campo para ScoreLine.

Renderiza:
1. Cancha de básquetbol (NBA) o campo de fútbol con los titulares ubicados por posición,
   foto circular (con fallback a iniciales), dorsal y apellido.
2. Tablas enfrentadas de Alineaciones iniciales, Suplentes, Jugadores ausentes y Entrenadores.
"""
from __future__ import annotations

from html import escape as _esc
import streamlit as st

_CSS = """
<style>
.sl-al-wrap { font-family: var(--pl-font-sans, 'Inter', sans-serif); color: #0F172A; }
.sl-al-court-box {
    position: relative;
    width: 100%;
    max-width: 460px;
    margin: 0 auto 16px;
    aspect-ratio: 3 / 4.25;
    border-radius: 18px;
    overflow: hidden;
    /* parqué de arce: tablas finas con vetas suaves y un leve brillo de barniz */
    background:
        radial-gradient(120% 70% at 50% 50%, rgba(255, 255, 255, 0.16), transparent 70%),
        repeating-linear-gradient(90deg, rgba(120, 72, 30, 0.10) 0 1px, transparent 1px 15px),
        repeating-linear-gradient(90deg, #D9A066 0 15px, #D29758 15px 30px, #DCA56C 30px 45px, #CF9354 45px 60px);
    border: 6px solid #3B2A1A;
    box-shadow: 0 16px 36px -16px rgba(15, 23, 42, 0.45);
}
.sl-al-court-box.is-futbol {
    background: repeating-linear-gradient(
        180deg,
        #166534 0px,
        #166534 38px,
        #15803D 38px,
        #15803D 76px
    );
    border-color: rgba(255, 255, 255, 0.25);
}
.sl-al-svg {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
}
.sl-al-team-logo {
    position: absolute;
    width: 34px;
    height: 34px;
    object-fit: contain;
    z-index: 3;
    filter: drop-shadow(0 2px 6px rgba(15, 23, 42, 0.2));
}
.sl-al-team-logo.top { top: 10px; left: 12px; }
.sl-al-team-logo.bot { bottom: 10px; right: 12px; }
.sl-al-wm {
    position: absolute;
    right: 14px;
    top: 50%;
    transform: translateY(-50%);
    font-size: 0.62rem;
    font-weight: 800;
    letter-spacing: 0.14em;
    color: rgba(59, 42, 26, 0.35);
    text-transform: uppercase;
    pointer-events: none;
    z-index: 2;
}
.sl-al-court-box.is-futbol .sl-al-wm { color: rgba(255, 255, 255, 0.40); }
.sl-al-player {
    position: absolute;
    transform: translate(-50%, -50%);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 3px;
    z-index: 4;
    width: 96px;
    pointer-events: auto;
}
.sl-al-avatar {
    width: 44px;
    height: 44px;
    border-radius: 50%;
    overflow: hidden;
    display: grid;
    place-items: center;
    background: #FFFFFF;
    border: 2px solid #4F46E5;
    box-shadow: 0 4px 12px -2px rgba(15, 23, 42, 0.25);
    position: relative;
}
.sl-al-player.is-bot .sl-al-avatar { border-color: #0F172A; }
.sl-al-avatar img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: 50% 15%;
    display: block;
}
.sl-al-init {
    font-size: 0.72rem;
    font-weight: 800;
    color: #1E1B4B;
    letter-spacing: 0.02em;
}
.sl-al-pill {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    max-width: 100%;
    padding: 2px 7px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.96);
    border: 1px solid #CBD5E1;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.10);
    font-size: 0.70rem;
    line-height: 1.25;
    white-space: nowrap;
}
.sl-al-num {
    font-family: var(--pl-font-mono, monospace);
    font-weight: 800;
    color: #4F46E5;
    font-size: 0.68rem;
}
.sl-al-player.is-bot .sl-al-num { color: #0F172A; }
.sl-al-name {
    font-weight: 700;
    color: #0F172A;
    overflow: hidden;
    text-overflow: ellipsis;
}

/* Secciones inferiores: Titulares, Suplentes, Ausentes, Entrenadores */
.sl-al-sec {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 12px 14px;
    margin-bottom: 12px;
    box-shadow: 0 2px 10px -4px rgba(15, 23, 42, 0.05);
}
.sl-al-sec-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
    padding-bottom: 6px;
    border-bottom: 1px solid #F1F5F9;
}
.sl-al-sec-title {
    font-size: 0.88rem;
    font-weight: 800;
    color: #0F172A;
    letter-spacing: -0.01em;
}
.sl-al-teams-hdr {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #64748B;
    margin-bottom: 6px;
}
.sl-al-teams-hdr span:last-child { text-align: right; }
.sl-al-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
}
.sl-al-col { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.sl-al-row {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 0.80rem;
    padding: 4px 6px;
    border-radius: 8px;
    background: #F8FAFC;
    min-width: 0;
}
.sl-al-col.right .sl-al-row { flex-direction: row-reverse; text-align: right; }
.sl-al-rnum {
    font-family: var(--pl-font-mono, monospace);
    font-size: 0.73rem;
    font-weight: 800;
    color: #4F46E5;
    min-width: 20px;
    text-align: center;
    flex-shrink: 0;
}
.sl-al-col.right .sl-al-rnum { color: #0F172A; }
.sl-al-rnom {
    font-weight: 600;
    color: #0F172A;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.sl-al-rpos {
    font-size: 0.67rem;
    font-weight: 700;
    color: #64748B;
    background: #E2E8F0;
    padding: 1px 5px;
    border-radius: 4px;
    flex-shrink: 0;
}
.sl-al-rstat {
    font-size: 0.68rem;
    color: #64748B;
    margin-left: auto;
    white-space: nowrap;
}
.sl-al-col.right .sl-al-rstat { margin-left: 0; margin-right: auto; }
.sl-al-inj {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: 6px 8px;
    border-radius: 8px;
    background: #FFF1F2;
    border: 1px solid #FECDD3;
    font-size: 0.78rem;
}
.sl-al-inj.is-warn { background: #FFFBEB; border-color: #FDE68A; }
.sl-al-inj-nom { font-weight: 700; color: #0F172A; }
.sl-al-inj-mot { font-size: 0.70rem; color: #9F1239; font-weight: 600; }
.sl-al-inj.is-warn .sl-al-inj-mot { color: #B45309; }
@media (max-width: 640px) {
    .sl-al-court-box { max-width: 100%; }
    .sl-al-avatar { width: 38px; height: 38px; }
    .sl-al-player { width: 84px; }
    .sl-al-pill { font-size: 0.65rem; padding: 1px 6px; }
    .sl-al-grid, .sl-al-teams-hdr { gap: 8px; }
    .sl-al-row { font-size: 0.75rem; padding: 4px 5px; }
    .sl-al-rstat { display: none; }
}
</style>
"""


def _apellido(nombre: str) -> str:
    """Devuelve apellido legible para la pastilla en cancha (ej. 'S. Curry' -> 'Curry', 'D. Acuff Jr.' -> 'Acuff Jr.')."""
    s = (nombre or "").strip()
    if not s:
        return "?"
    partes = s.split()
    if len(partes) == 1:
        return s
    if len(partes[0]) <= 2 or partes[0].endswith("."):
        return " ".join(partes[1:])
    if len(partes) >= 3 and partes[-1] in ("Jr.", "Sr.", "II", "III", "IV"):
        return " ".join(partes[-2:])
    return partes[-1]


def _iniciales(nombre: str) -> str:
    partes = [p for p in (nombre or "").replace(".", "").split() if p]
    if not partes:
        return "?"
    if len(partes) == 1:
        return partes[0][:2].upper()
    return (partes[0][0] + partes[-1][0]).upper()


def _completar_fotos_futbol(jugadores: list[dict]) -> None:
    """ESPN casi no publica caras de futbolistas: las que faltan se buscan en Wikipedia (fotos_jugadores)."""
    faltan = [j for j in jugadores if not j.get("foto")]
    if not faltan:
        return
    try:
        import fotos_jugadores
        halladas = fotos_jugadores.fotos([j.get("nom_largo") or j.get("nom") or "" for j in faltan], "futbol")
    except Exception:  # noqa: BLE001
        return
    for j in faltan:
        url = halladas.get(j.get("nom_largo") or j.get("nom") or "")
        if url:
            j["foto"] = url


def _aplicar_recortes(jugadores: list[dict]) -> int:
    """Pone la cabeza sin fondo (recorte.py) a los que ya la tienen lista. Devuelve cuántas siguen en proceso."""
    for j in jugadores:   # los recortes de ESPN ya vienen sin fondo: se usan tal cual
        if "espncdn.com" in str(j.get("foto") or ""):
            j["foto_recorte"] = j["foto"]
    try:
        import recorte
        listas, pendientes = recorte.cabezas([j.get("foto") or "" for j in jugadores if not j.get("foto_recorte")])
    except Exception:  # noqa: BLE001
        return 0
    for j in jugadores:
        uri = listas.get(j.get("foto") or "")
        if uri:
            j["foto_recorte"] = uri
    return pendientes


def _headshot_url(jugador: dict, es_nba: bool) -> str:
    if jugador.get("foto"):
        return str(jugador["foto"])
    pid = str(jugador.get("id") or "").strip()
    if es_nba and pid.isdigit():
        return f"https://a.espncdn.com/i/headshots/nba/players/full/{pid}.png"
    return ""


def _ubicar_quinteto_nba(titulares: list[dict], mitad: str) -> list[tuple[dict, float, float]]:
    """Asigna coordenadas (x%, y%) en la cancha vertical para los 5 titulares NBA sin superposiciones."""
    if mitad == "top":
        slots = {
            "G1": (27.0, 35.5),
            "G2": (73.0, 35.5),
            "C":  (50.0, 24.5),
            "F1": (24.0, 12.5),
            "F2": (76.0, 12.5),
        }
    else:
        slots = {
            "G1": (27.0, 64.5),
            "G2": (73.0, 64.5),
            "C":  (50.0, 75.5),
            "F1": (24.0, 87.5),
            "F2": (76.0, 87.5),
        }

    asignados: dict[str, dict] = {}
    sobrantes: list[dict] = []

    for j in titulares[:5]:
        pos = str(j.get("pos") or "").upper()
        colocado = False
        if pos in ("PG", "SG", "G"):
            for k in ("G1", "G2"):
                if k not in asignados:
                    asignados[k] = j
                    colocado = True
                    break
        elif pos == "C":
            if "C" not in asignados:
                asignados["C"] = j
                colocado = True
        elif pos in ("SF", "PF", "F"):
            for k in ("F1", "F2"):
                if k not in asignados:
                    asignados[k] = j
                    colocado = True
                    break
        if not colocado:
            sobrantes.append(j)

    orden_slots = ("F1", "F2", "C", "G1", "G2")
    for j in sobrantes:
        for k in orden_slots:
            if k not in asignados:
                asignados[k] = j
                break

    return [(asignados[k], *slots[k]) for k in orden_slots if k in asignados]


def _ubicar_once_futbol(titulares: list[dict], mitad: str) -> list[tuple[dict, float, float]]:
    """Ubica hasta 11 titulares de fútbol en su mitad de campo según posición aproximada."""
    arqs, defs, meds, dels = [], [], [], []
    for j in titulares[:11]:
        p = str(j.get("pos") or "").upper()
        if p in ("G", "GK", "POR", "ARQ"):
            arqs.append(j)
        elif p in ("D", "DF", "DEF", "CB", "LB", "RB", "WB", "LWB", "RWB"):
            defs.append(j)
        elif p in ("F", "FW", "ST", "CF", "LW", "RW", "DEL"):
            dels.append(j)
        else:
            meds.append(j)

    if not arqs and titulares:
        arqs = [titulares[0]]
        for lst in (defs, meds, dels):
            if titulares[0] in lst:
                lst.remove(titulares[0])

    lineas = [
        (arqs, 7.0 if mitad == "top" else 93.0),
        (defs, 17.5 if mitad == "top" else 82.5),
        (meds, 30.0 if mitad == "top" else 70.0),
        (dels, 41.5 if mitad == "top" else 58.5),
    ]
    out = []
    for grupo, y in lineas:
        n = len(grupo)
        if not n:
            continue
        for i, j in enumerate(grupo):
            x = 50.0 if n == 1 else (16.0 + (68.0 * i / (n - 1)))
            out.append((j, x, y))
    return out


@st.cache_data(show_spinner=False)
def _icono_b64() -> str:
    import base64
    import os
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "scoreline_icon.png")
    try:
        with open(ruta, "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")
    except OSError:
        return ""


def _svg_cancha_nba(color_top: str = "#1E1B4B", color_bot: str = "#DC2626") -> str:
    """Cancha NBA vertical con proporciones reales (94 x 50 pies), estilo transmisión:
    la pintura se tiñe sobre la madera (multiply), líneas blancas finas, aros y logo central discreto."""
    ico = _icono_b64()
    logo = (f'<image href="data:image/png;base64,{ico}" x="131" y="193.5" width="38" height="38" opacity=".55" '
            'style="mix-blend-mode:multiply"/>') if ico else ""
    return (
        '<svg class="sl-al-svg" viewBox="0 0 300 425" preserveAspectRatio="none" aria-hidden="true">'
        '<defs>'
        '<radialGradient id="slBrillo" cx="50%" cy="45%" r="70%">'
        '<stop offset="0" stop-color="#FFFFFF" stop-opacity=".18"/><stop offset=".6" stop-color="#FFFFFF" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#3B2412" stop-opacity=".22"/></radialGradient>'
        '</defs>'
        # pintura teñida (deja ver la veta) y arco del tiro libre
        f'<g style="mix-blend-mode:multiply">'
        f'<rect x="102" y="10" width="96" height="86" fill="{color_top}" fill-opacity=".72"/>'
        f'<rect x="102" y="329" width="96" height="86" fill="{color_bot}" fill-opacity=".72"/>'
        f'<circle cx="150" cy="212.5" r="30" fill="none" stroke="{color_top}" stroke-opacity=".0"/>'
        '</g>'
        f'{logo}'
        '<g fill="none" stroke="#FFFFFF" stroke-width="1.5" stroke-opacity=".92" stroke-linecap="round">'
        '<rect x="10" y="10" width="280" height="405"/>'
        '<line x1="10" y1="212.5" x2="290" y2="212.5"/>'
        '<circle cx="150" cy="212.5" r="30"/>'
        '<circle cx="150" cy="212.5" r="9"/>'
        # mitad superior
        '<rect x="102" y="10" width="96" height="86"/>'
        '<rect x="114" y="10" width="72" height="86" stroke-opacity=".55"/>'
        '<path d="M 120 96 A 30 30 0 0 0 180 96"/>'
        '<path d="M 120 96 A 30 30 0 0 1 180 96" stroke-dasharray="4 5" stroke-opacity=".7"/>'
        '<path d="M 28 10 L 28 62 A 128 128 0 0 0 272 62 L 272 10"/>'
        '<path d="M 140 29 A 10 10 0 0 0 160 29"/>'
        '<line x1="134" y1="21" x2="166" y2="21" stroke-width="2.2"/>'
        # mitad inferior
        '<rect x="102" y="329" width="96" height="86"/>'
        '<rect x="114" y="329" width="72" height="86" stroke-opacity=".55"/>'
        '<path d="M 120 329 A 30 30 0 0 1 180 329"/>'
        '<path d="M 120 329 A 30 30 0 0 0 180 329" stroke-dasharray="4 5" stroke-opacity=".7"/>'
        '<path d="M 28 415 L 28 363 A 128 128 0 0 1 272 363 L 272 415"/>'
        '<path d="M 140 396 A 10 10 0 0 1 160 396"/>'
        '<line x1="134" y1="404" x2="166" y2="404" stroke-width="2.2"/>'
        '</g>'
        # aros
        '<circle cx="150" cy="27.5" r="4.6" fill="none" stroke="#E4572E" stroke-width="1.6"/>'
        '<circle cx="150" cy="397.5" r="4.6" fill="none" stroke="#E4572E" stroke-width="1.6"/>'
        '<rect x="0" y="0" width="300" height="425" fill="url(#slBrillo)"/>'
        '</svg>'
    )


def _extraer_lesiones_y_dts(resumen_json: dict | None, hid: str, aid: str) -> tuple[dict, dict]:
    """Extrae jugadores ausentes (lesionados) y entrenadores desde el summary JSON de ESPN."""
    ausentes = {"h": [], "a": []}
    dts = {"h": "", "a": ""}
    if not isinstance(resumen_json, dict):
        return ausentes, dts

    for blk in (resumen_json.get("injuries") or []):
        tid = str((blk.get("team") or {}).get("id") or "")
        lado = "h" if tid == hid else ("a" if tid == aid else None)
        if not lado:
            continue
        for inj in (blk.get("injuries") or []):
            ath = inj.get("athlete") or {}
            nom = ath.get("shortName") or ath.get("displayName") or ""
            if not nom:
                continue
            status = str(inj.get("status") or "").strip()
            det = inj.get("details") or {}
            tipo = str(det.get("type") or det.get("detail") or "").strip()
            motivo = f"{status} · {tipo}" if (status and tipo) else (status or tipo or "Ausente")
            ausentes[lado].append({
                "nom": nom,
                "motivo": motivo,
                "grave": status.lower() in ("out", "suspended", "injured reserve"),
            })

    for rb in (resumen_json.get("rosters") or []):
        tid = str((rb.get("team") or {}).get("id") or "")
        lado = "h" if tid == hid else ("a" if tid == aid else None)
        if not lado:
            continue
        coaches = rb.get("coaches") or []
        if coaches and isinstance(coaches[0], dict):
            dts[lado] = coaches[0].get("displayName") or coaches[0].get("lastName") or ""

    return ausentes, dts


def _nota(j: dict, cls: str = "") -> str:
    import centro_partido
    return centro_partido.nota_html(j.get("nota"), cls)


def _html_jugador_en_cancha(j: dict, x: float, y: float, es_bot: bool, es_nba: bool, color: str = "") -> str:
    nom = str(j.get("nom") or "?")
    ap = _esc(_apellido(nom))
    dorsal = _esc(str(j.get("dorsal") or "•"))
    ini = _esc(_iniciales(nom))
    url = _headshot_url(j, es_nba)
    cls_bot = " is-bot" if es_bot else ""
    # NBA: recortes de ESPN de pie sobre la cancha. Fútbol: retrato redondo para todos (casi todas las fotos traen fondo)
    retrato = " is-retrato" if url and not es_nba else ""
    if url:
        avatar_inner = (
            f'<img src="{_esc(url)}" alt="{ap}" loading="lazy" '
            f'onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'block\';">'
            f'<span class="sl-al-init" style="display:none;">{ini}</span>'
        )
    else:
        avatar_inner = f'<span class="sl-al-init">{ini}</span>'

    return (
        f'<div class="sl-al-player{cls_bot}" style="left:{x:.1f}%;top:{y:.1f}%;--eq:{_esc(color or "#1E1B4B")};" title="{_esc(nom)}">'
        f'  <div class="sl-al-avatar-wrap{retrato}"><div class="sl-al-avatar">{avatar_inner}</div>{_nota(j, "en-cancha")}'
        f'  <div class="sl-al-pill"><span class="sl-al-num">{dorsal}</span><span class="sl-al-name">{ap}</span></div></div>'
        f'</div>'
    )


def _filas_lista(lista: list[dict], derecha: bool = False) -> str:
    if not lista:
        return '<div style="font-size:.75rem;color:#94A3B8;padding:4px 6px;">Sin datos</div>'
    items = []
    for f in lista:
        dorsal = _esc(str(f.get("dorsal") or "•"))
        nom = _esc(str(f.get("nom") or ""))
        pos = f'<span class="sl-al-rpos">{_esc(f["pos"])}</span>' if f.get("pos") else ""
        stat = f'<span class="sl-al-rstat">{_esc(f["stats"])}</span>' if f.get("stats") else ""
        items.append(
            f'<div class="sl-al-row">'
            f'<span class="sl-al-rnum">{dorsal}</span>'
            f'<span class="sl-al-rnom">{nom}</span>'
            f'{pos}{stat}{_nota(f, "en-lista")}'
            f'</div>'
        )
    return "".join(items)


def render(parsed: dict, resumen_json: dict | None, m: dict, es_nba: bool = True):
    """Renderiza el tablero profesional de alineaciones (cancha + iniciales + suplentes + ausentes + DTs)."""
    st.markdown(_CSS, unsafe_allow_html=True)
    h, a = m["home"], m["away"]
    hid, aid = str(h.get("id") or ""), str(a.get("id") or "")

    alin_h = (parsed.get("alineaciones") or {}).get("h") or {"titulares": [], "suplentes": [], "formacion": ""}
    alin_a = (parsed.get("alineaciones") or {}).get("a") or {"titulares": [], "suplentes": [], "formacion": ""}
    ausentes, dts = _extraer_lesiones_y_dts(resumen_json, hid, aid)

    tit_h, tit_a = alin_h.get("titulares") or [], alin_a.get("titulares") or []
    sup_h, sup_a = alin_h.get("suplentes") or [], alin_a.get("suplentes") or []
    if not es_nba:
        _completar_fotos_futbol(tit_h + tit_a)

    hay_titulares = bool(tit_h or tit_a)
    hay_algo = hay_titulares or bool(sup_h or sup_a or ausentes["h"] or ausentes["a"])

    if not hay_algo:
        st.info("Alineación oficial aún no publicada (se habilita cerca del inicio del partido).")
        return

    # 1. Cancha visual con titulares (arriba = visitante, abajo = local)
    def _cancha():
        ubicador = _ubicar_quinteto_nba if es_nba else _ubicar_once_futbol
        import centro_partido
        col_h, col_a = centro_partido.colores(resumen_json, m)
        if es_nba:
            nodos_top = [_html_jugador_en_cancha(j, x, y, False, es_nba, col_a) for j, x, y in ubicador(tit_a, "top")]
            nodos_bot = [_html_jugador_en_cancha(j, x, y, True, es_nba, col_h) for j, x, y in ubicador(tit_h, "bot")]
        else:   # fútbol: cada jugador en su puesto de la formación, en busto sin fondo con su nota
            import cancha_futbol as cf
            st.markdown(cf.CSS, unsafe_allow_html=True)
            _aplicar_recortes(tit_h + tit_a)
            fig = lambda j, x, y: cf.figura_html(j, x, y, _nota(j, "en-fp"))  # noqa: E731
            nodos_top = [fig(j, x, y) for j, x, y in cf.ubicar(tit_a, "top", alin_a.get("formacion"))]
            nodos_bot = [fig(j, x, y) for j, x, y in cf.ubicar(tit_h, "bot", alin_h.get("formacion"))]
        def _equipo(t, lado):
            if es_nba:
                nota = centro_partido.nota_equipo(resumen_json, t.get("id"))
            else:   # fútbol: promedio de las notas de sus titulares (Ø junto al escudo)
                import cancha_futbol as cf
                nota = cf.nota_media(tit_h if lado == "bot" else tit_a)
            logo = f'<img src="{_esc(t["logo"])}" alt="">' if t.get("logo") else f'<b>{_esc((t.get("abrev") or "")[:3])}</b>'
            badge = centro_partido.nota_html(nota, "en-equipo") if nota is not None else ""
            return (f'<div class="sl-al-team {lado}" title="{_esc(t["nombre"])}'
                    f'{" · nota del equipo " + format(nota, ".1f") if nota is not None else ""}">{logo}{badge}</div>')
        logo_top, logo_bot = _equipo(a, "top"), _equipo(h, "bot")
        if es_nba:
            svg = _svg_cancha_nba(col_a, col_h)   # arriba la visita, abajo el local
        else:
            import cancha_futbol as cf
            svg = cf.svg_cancha()
        cls_f = "" if es_nba else " is-futbol"

        st.markdown(
            f'<div class="sl-al-wrap"><div class="sl-al-court-box{cls_f}">'
            f'{svg}{logo_top}{logo_bot}'
            f'{"".join(nodos_top)}{"".join(nodos_bot)}'
            f'</div></div>',
            unsafe_allow_html=True,
        )

    if hay_titulares:
        if not es_nba and _aplicar_recortes(tit_h + tit_a):
            # caras sin fondo en proceso (segundo plano): la cancha se vuelve a dibujar sola hasta tenerlas todas
            st.fragment(run_every=3)(_cancha)()
        else:
            _cancha()

    hdr_teams = (
        f'<div class="sl-al-teams-hdr">'
        f'<span>{_esc(a.get("abrev") or a.get("nombre"))} (Visita)</span>'
        f'<span>{_esc(h.get("abrev") or h.get("nombre"))} (Local)</span>'
        f'</div>'
    )

    # 2. Alineaciones iniciales
    if hay_titulares:
        st.markdown(
            f'<div class="sl-al-sec">'
            f'<div class="sl-al-sec-head"><span class="sl-al-sec-title">Alineaciones iniciales</span></div>'
            f'{hdr_teams}'
            f'<div class="sl-al-grid">'
            f'<div class="sl-al-col">{_filas_lista(tit_a)}</div>'
            f'<div class="sl-al-col right">{_filas_lista(tit_h, True)}</div>'
            f'</div></div>',
            unsafe_allow_html=True,
        )

    # 3. Suplentes
    if sup_h or sup_a:
        st.markdown(
            f'<div class="sl-al-sec">'
            f'<div class="sl-al-sec-head"><span class="sl-al-sec-title">Suplentes</span></div>'
            f'{hdr_teams}'
            f'<div class="sl-al-grid">'
            f'<div class="sl-al-col">{_filas_lista(sup_a)}</div>'
            f'<div class="sl-al-col right">{_filas_lista(sup_h, True)}</div>'
            f'</div></div>',
            unsafe_allow_html=True,
        )

    # 4. Jugadores ausentes
    if ausentes["h"] or ausentes["a"]:
        def _filas_inj(lst: list[dict]) -> str:
            if not lst:
                return '<div style="font-size:.75rem;color:#94A3B8;padding:4px 6px;">Sin bajas reportadas</div>'
            return "".join(
                f'<div class="sl-al-inj{" is-warn" if not x["grave"] else ""}">'
                f'<span class="sl-al-inj-nom">{_esc(x["nom"])}</span>'
                f'<span class="sl-al-inj-mot">{_esc(x["motivo"])}</span>'
                f'</div>'
                for x in lst
            )

        st.markdown(
            f'<div class="sl-al-sec">'
            f'<div class="sl-al-sec-head"><span class="sl-al-sec-title">Jugadores ausentes</span></div>'
            f'{hdr_teams}'
            f'<div class="sl-al-grid">'
            f'<div class="sl-al-col">{_filas_inj(ausentes["a"])}</div>'
            f'<div class="sl-al-col right">{_filas_inj(ausentes["h"])}</div>'
            f'</div></div>',
            unsafe_allow_html=True,
        )

    # 5. Entrenadores
    if dts["h"] or dts["a"]:
        st.markdown(
            f'<div class="sl-al-sec">'
            f'<div class="sl-al-sec-head"><span class="sl-al-sec-title">Entrenadores</span></div>'
            f'{hdr_teams}'
            f'<div class="sl-al-grid">'
            f'<div class="sl-al-col"><div class="sl-al-row"><span class="sl-al-rnom">{_esc(dts["a"] or "—")}</span></div></div>'
            f'<div class="sl-al-col right"><div class="sl-al-row"><span class="sl-al-rnom">{_esc(dts["h"] or "—")}</span></div></div>'
            f'</div></div>',
            unsafe_allow_html=True,
        )
