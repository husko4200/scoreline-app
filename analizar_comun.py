"""Piezas comunes de los analizadores de rachas de NBA y Tenis (Rachas › … › Analizar rachas).

Usan el mismo diseño y la misma matemática que el de fútbol (analizar_futbol.py): la tarjeta de la mejor racha, la
apuesta sugerida con la cuota de la casa (probabilidad ScoreLine y valor esperado) y el ranking.
"""
from __future__ import annotations

from html import escape as _esc

import streamlit as st

import analizar_futbol as af

CSS = af.CSS + """<style>
.af-av { width: 52px; height: 52px; flex: none; border-radius: 50%; object-fit: cover; object-position: 50% 15%; background: #F4F4F5; }
.af-ini { width: 24px; height: 24px; border-radius: 50%; display: grid; place-items: center; font-size: .58rem; font-weight: 800;
  background: #EEF2FF; color: #4338CA; }
.af-ini.is-grande { width: 52px; height: 52px; font-size: 1rem; flex: none; }
.af-row img.af-av-s { border-radius: 50%; object-fit: cover; object-position: 50% 15%; }
@media (prefers-color-scheme: dark) {
  html:root body .af-ini { background: rgba(99, 102, 241, .22); color: #C7D2FE; }
  html:root body .af-av { background: rgba(255, 255, 255, .08); }
}
</style>"""

n = af._n
cuota_txt = af._cuota
fecha_txt = af._fecha_txt


def racha_actual(oks: list[bool]) -> int:
    return af.racha_actual(oks)


def iniciales(nombre: str) -> str:
    return "".join(p[0] for p in str(nombre).replace(".", " ").split()[:2]).upper() or "?"


def evaluar_vals(vals: list[float], oks: list[bool], filas: list, minimo: int) -> dict | None:
    """Resumen de una ventana ya filtrada (del más antiguo al más reciente)."""
    if len(vals) < minimo:
        return None
    return {"racha": racha_actual(oks), "hits": sum(oks), "n": len(vals), "prom": sum(vals) / len(vals),
            "vals": vals, "oks": oks, "rows": filas}


def ordenar(lista: list[dict], menos: bool) -> list[dict]:
    """Racha actual, después % de aciertos y después el promedio (alto si se busca «más», bajo si «menos»)."""
    return sorted(lista, key=lambda x: (-x["racha"], -x["hits"] / x["n"], x["prom"] if menos else -x["prom"]))


def cerrar_apuesta(ap: dict, hits: int, total: int, p_mercado: float | None) -> dict:
    """Completa la apuesta con la probabilidad ScoreLine, el valor esperado y la cuota mínima con valor a favor."""
    p = af.probabilidad(hits, total, p_mercado)
    ap.update(prob=p, hits=hits, n=total, minima=1 / p if p > 0 else None)
    if ap.get("cuota"):
        ve = p * ap["cuota"] - 1
        ap.update(ve=ve, veredicto=af.veredicto(ve))
    return ap


def fichas(items: list[tuple[str, bool, str]]) -> str:
    """[(texto, se cumplió, detalle al pasar el mouse)] del más antiguo al más reciente."""
    return "".join(f'<span class="af-f{" is-on" if ok else ""}" title="{_esc(tip)}">{_esc(txt)}</span>' for txt, ok, tip in items)


def _avatar(img: str, nombre: str, grande: bool = True, foto: bool = False) -> str:
    if img:
        cls = "af-av" if foto and grande else ("af-av-s" if foto else "")
        return f'<img class="{cls}" src="{_esc(img, quote=True)}" alt="" loading="lazy">'
    return f'<span class="af-ini{" is-grande" if grande else ""}">{_esc(iniciales(nombre))}</span>'


def bloque_apuesta(ap: dict, nota_base: str = "") -> str:
    """Próximo partido + apuesta sugerida con la cuota de la casa (o la cuota mínima desde la que conviene)."""
    if not ap.get("partido"):
        return f'<div class="af-prox"><span>Próximo partido</span><b>{_esc(ap.get("nota") or "Sin fecha")}</b></div>'
    prox = (f'<div class="af-prox"><span>Próximo partido</span><b>{_esc(ap["prox_txt"])}</b>'
            f'<em>{_esc(ap.get("fecha_txt") or "")}</em></div>')
    if ap.get("cuota"):
        ve = ap["ve"]
        cls = {"rentable": "ok", "ajustada": "eq", "no": "no"}[ap["veredicto"]]
        txt = {"rentable": "Valor a favor", "ajustada": "Cuota justa", "no": "Sin valor"}[ap["veredicto"]]
        cuota = (f'<div class="af-odd"><small>{_esc(ap["casa"])}</small><b>{cuota_txt(ap["cuota"])}</b></div>'
                 f'<div class="af-kpi"><small>Prob. ScoreLine</small><b>{round(100 * ap["prob"])}%</b></div>'
                 f'<div class="af-kpi"><small>Valor esperado</small><b>{"+" if ve >= 0 else ""}{round(100 * ve)}%</b></div>'
                 f'<div class="af-ver is-{cls}">{txt}</div>')
    else:
        cuota = (f'<div class="af-odd is-sin"><small>Cuota</small><b>sin publicar</b></div>'
                 f'<div class="af-kpi"><small>Prob. ScoreLine</small><b>{round(100 * ap["prob"])}%</b></div>'
                 f'<div class="af-kpi"><small>Con valor desde</small><b>{cuota_txt(ap["minima"])}</b></div>'
                 '<div class="af-ver is-eq">Compara la cuota</div>')
    base = f'{ap["hits"]} de {ap["n"]} partidos recientes' + (f" {nota_base}" if nota_base else "")
    nota = f'<div class="af-nota">{_esc(ap["nota"])}</div>' if ap.get("nota") else ""
    return (f'{prox}<div class="af-bet"><div class="af-bet-t"><span>Apuesta sugerida</span><b>{_esc(ap["texto"])}</b>'
            f'<em>Basada en {_esc(base)}.</em></div><div class="af-bet-n">{cuota}</div></div>{nota}')


def tarjeta(kick: str, img: str, nombre: str, frase: str, mejor: dict, stats_txt: str, fichas_html: str,
            apuesta_html: str, foto: bool = False, extra: str = "", prefijo: str = "🔥 Mejor racha",
            numero: str | None = None, linea: str | None = None) -> str:
    """La tarjeta de la mejor racha (mismo diseño que la de fútbol). `numero` y `linea` reemplazan la racha como cifra
    grande y como frase bajo el nombre (la NBA destaca el % de aciertos con la línea de la casa)."""
    numero = str(mejor["racha"]) if numero is None else numero
    linea = f'{mejor["racha"]} {frase}' if linea is None else linea
    return (f'<div class="af-best"><div class="af-kick">{_esc(prefijo)} · {_esc(kick)}</div>'
            f'<div class="af-hd">{_avatar(img, nombre, True, foto)}<div class="af-id"><b>{_esc(nombre)}</b>'
            f'<span>{_esc(linea)}</span></div><div class="af-num"><strong>{_esc(numero)}</strong></div></div>'
            f'<div class="af-stats">Cumplió <b>{mejor["hits"]} de {mejor["n"]}</b> · {_esc(stats_txt)}</div>'
            f'<div class="af-fichas">{fichas_html}</div>{apuesta_html}{extra}</div>')


def tabla(filas: list[dict], etiqueta: str, col_prom: str, foto: bool = False) -> str:
    """Ranking: [{"img", "nombre", "racha", "hits", "n", "prom_txt", "prox"}]."""
    cuerpo = "".join(
        f'<div class="af-row"><span class="af-pos">{i}</span>{_avatar(f.get("img") or "", f["nombre"], False, foto)}'
        f'<b class="af-team">{_esc(f["nombre"])}</b><span class="af-r"><strong>{f["racha"]}</strong> seguidos</span>'
        f'<span class="af-h">{f["hits"]}/{f["n"]}</span><span class="af-p">{_esc(f["prom_txt"])}</span>'
        f'<span class="af-nx">{_esc(f["prox"])}</span></div>'
        for i, f in enumerate(filas, start=1))
    cab = (f'<div class="af-row af-cab"><span class="af-pos">#</span><span></span><span class="af-team">{_esc(etiqueta)}</span>'
           f'<span class="af-r">Racha</span><span class="af-h">Cumplió</span><span class="af-p">{_esc(col_prom)}</span>'
           '<span class="af-nx">Próximo</span></div>')
    return f'<div class="af-tabla">{cab}{cuerpo}</div>'


PIE = ('<div class="af-pie">Prob. ScoreLine: veces que se cumplió en los partidos recientes, ajustada hacia la probabilidad '
       'de la casa sin su margen cuando hay cuota. Valor esperado = probabilidad × cuota − 1: si es positivo, la cuota paga '
       'más de lo que debería. Las rachas describen lo que ya pasó y no garantizan el próximo resultado. +18</div>')


# ================================================================ selector «¿Qué … buscas?» (NBA y tenis)
def _elegir(estado: str, valor_: str) -> None:
    st.session_state[estado] = valor_


def selector(prefijo: str, estado: str, sueltos: list[tuple[str, str]], grupos: list[tuple[str, list[tuple[str, str]]]],
              actual: str, sufijo, titulo: str = "¿Qué mercado buscas?") -> None:
    """Opciones en cápsula y, para las que tienen «más / menos», un mini menú al pasar el mouse (o tocarlas): el mismo
    diseño de fútbol (analizar_futbol.css_menu)."""
    st.markdown(f'<div class="af-lbl">{_esc(titulo)}</div>', unsafe_allow_html=True)
    with st.container(key=f"{prefijo}_tipos", horizontal=True, gap="small"):
        for clave, texto in sueltos:
            st.button(texto, key=f"{prefijo}_t_{clave}", type="primary" if actual == clave else "secondary",
                      on_click=_elegir, args=(estado, clave))
        for i, (nombre, opciones) in enumerate(grupos):
            elegido = actual in {c for c, _ in opciones}
            etiqueta = nombre + (f" · {sufijo(actual)}" if elegido else "")
            with st.container(key=f"{prefijo}_grp_{i}{'_on' if elegido else ''}"):
                st.markdown(f'<span class="af-chip" tabindex="0" role="button" aria-haspopup="menu">{_esc(etiqueta)}'
                            '<i aria-hidden="true"></i></span>', unsafe_allow_html=True)
                with st.container(key=f"{prefijo}_menu_{i}"):
                    for clave, texto in opciones:
                        st.button(texto, key=f"{prefijo}_t_{clave.replace(':', '_')}", use_container_width=True,
                                  type="primary" if actual == clave else "secondary", on_click=_elegir, args=(estado, clave))
