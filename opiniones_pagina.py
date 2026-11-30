"""Página «Opiniones»: los usuarios registrados puntúan ScoreLine de 1 a 5 estrellas y dejan un comentario.

  · Izquierda: la nota promedio con el reparto por estrellas y el formulario («Deja tu opinión» o, si ya opinó,
    «Tu opinión» para editarla o borrarla). Sin sesión, una invitación a iniciarla.
  · Derecha: las opiniones, con filtro por estrellas, orden y «Ver más».
  · Administradores (rol «admin»): cada opinión tiene «Eliminar» (con confirmación) y muestra el correo del autor.

Todo va dentro de un fragmento: puntuar, filtrar o borrar no recarga el resto de la app. Datos y reglas en
opiniones.py; estilos en tema.py (bloque «Opiniones»).
"""
from __future__ import annotations

from html import escape as _esc

import streamlit as st

import auth
import opiniones as op
import tema

POR_PAGINA = 8
_FILTROS = ["Todas", "5 ★", "4 ★", "3 ★", "2 ★", "1 ★"]


# ---------------------------------------------------------------- piezas HTML
def _estrellas_html(valor: float, grande: bool = False) -> str:
    p = max(0.0, min(5.0, float(valor or 0))) / 5 * 100
    return (f'<span class="op-est{" es-grande" if grande else ""}" style="--p:{p:.0f}%" role="img" '
            f'aria-label="{valor:g} de 5 estrellas"></span>')


def _iniciales(nombre: str) -> str:
    partes = [p for p in str(nombre or "").split() if p]
    return "".join(p[0] for p in partes[:2]).upper() or "?"


def resumen_html(r: dict) -> str:
    total = r["total"]
    barras = "".join(
        f'<div class="op-barra"><span>{k}</span><i style="--p:{(n / total * 100) if total else 0:.0f}%"></i>'
        f'<em>{n}</em></div>' for k, n in r["por_estrella"].items())
    if total:
        nota = (f'<b>{r["promedio"]:.1f}</b>{_estrellas_html(r["promedio"], grande=True)}'
                f'<small>{total} opinión{"es" if total != 1 else ""}</small>')
    else:
        nota = '<b>–</b>' + _estrellas_html(0, grande=True) + '<small>Aún sin opiniones</small>'
    return f'<div class="op-res"><div class="op-res-nota">{nota}</div><div class="op-barras">{barras}</div></div>'


def opinion_html(o: dict, mia: bool, admin: bool) -> str:
    tono = int(o.get("id", "0")[:4] or "0", 16) % 360
    etiquetas = '<span class="op-tag es-tuya">Tu opinión</span>' if mia else ""
    cuando = op.hace(o.get("editado") or o.get("creado") or "")
    if o.get("editado"):
        cuando += " · editada"
    texto = "<br>".join(_esc(x) for x in str(o.get("texto", "")).split("\n"))
    correo = f'<small class="op-mail">{_esc(o.get("email", ""))}</small>' if admin else ""
    return (f'<div class="op-item"><span class="op-av" style="--h:{tono}">{_esc(_iniciales(o.get("nombre")))}</span>'
            f'<div class="op-cuerpo"><div class="op-cab"><b>{_esc(o.get("nombre") or "Usuario")}</b>{etiquetas}'
            f'<small>{_esc(cuando)}</small></div>{_estrellas_html(int(o.get("estrellas") or 0))}'
            f'<p>{texto}</p>{correo}</div></div>')


# ---------------------------------------------------------------- acciones (callbacks)
def _publicar(email: str, nombre: str) -> None:
    estrellas = st.session_state.get("op_estrellas")
    ok, msg = op.publicar(email, nombre, None if estrellas is None else estrellas + 1, st.session_state.get("op_texto", ""))
    st.session_state["op_aviso"] = (msg, ":material/check_circle:" if ok else ":material/error:")
    if ok:
        st.session_state.pop("op_cargado", None)   # vuelve a leer lo guardado (texto limpio)


def _eliminar(oid: str, email: str | None, admin: bool, propia: bool) -> None:
    ok, msg = op.eliminar(oid, email, admin)
    st.session_state["op_aviso"] = (msg, ":material/delete:" if ok else ":material/error:")
    if ok and propia:
        for k in ("op_texto", "op_estrellas", "op_cargado"):
            st.session_state.pop(k, None)


def _ver_mas() -> None:
    st.session_state["op_n"] = st.session_state.get("op_n", POR_PAGINA) + POR_PAGINA


def _reiniciar_pagina() -> None:
    st.session_state["op_n"] = POR_PAGINA


# ---------------------------------------------------------------- bloques
def _formulario(usr: dict | None) -> None:
    with st.container(key="op_form"):
        if not usr:
            st.markdown('<div class="op-form-cab"><b>Deja tu opinión</b><span>Cuéntanos qué te parece ScoreLine y qué '
                        'mejorarías. Para opinar necesitas una cuenta (es gratis).</span></div>', unsafe_allow_html=True)
            if st.button("Iniciar sesión para opinar", key="op_login", type="primary", icon=":material/login:",
                         use_container_width=True):
                st.session_state[auth.MODAL_KEY] = True
                st.rerun(scope="app")
            return
        email = str(usr.get("email") or "").lower()
        nombre = str(usr.get("nombre") or "Usuario")
        mia = op.de_usuario(email)
        marca = (mia or {}).get("editado") or (mia or {}).get("creado") or ""
        if st.session_state.get("op_cargado") != (email, marca):   # trae lo guardado al formulario (una vez)
            st.session_state["op_cargado"] = (email, marca)
            st.session_state["op_texto"] = (mia or {}).get("texto", "")
            if mia:
                st.session_state["op_estrellas"] = int(mia["estrellas"]) - 1
            else:
                st.session_state.pop("op_estrellas", None)
        titulo = "Tu opinión" if mia else "Deja tu opinión"
        sub = ("Puedes cambiarla cuando quieras: se reemplaza la anterior." if mia
               else "Puntúa ScoreLine y cuéntanos qué te gusta o qué mejorarías.")
        st.markdown(f'<div class="op-form-cab"><b>{titulo}</b><span>{sub}</span></div>', unsafe_allow_html=True)
        st.markdown('<div class="op-form-rot">Tu puntuación</div>', unsafe_allow_html=True)
        st.feedback("stars", key="op_estrellas")
        st.text_area("Tu comentario", key="op_texto", max_chars=op.MAX_LETRAS, height=130,
                     placeholder="¿Qué herramienta usas más? ¿Qué te gustaría que agreguemos?")
        st.button("Guardar cambios" if mia else "Publicar opinión", key="op_publicar", type="primary",
                  icon=":material/send:", use_container_width=True, on_click=_publicar, args=(email, nombre))
        if mia:
            with st.popover("Eliminar mi opinión", icon=":material/delete:", key="op_borrar_mia", use_container_width=True):
                st.markdown('<p class="op-confirma">¿Eliminar tu opinión? No se puede deshacer.</p>', unsafe_allow_html=True)
                st.button("Sí, eliminar", key="op_si_mia", type="primary", use_container_width=True,
                          on_click=_eliminar, args=(mia["id"], email, auth.es_admin(), True))


def _lista(todas: list[dict], email: str | None, admin: bool) -> None:
    with st.container(key="op_barra_lista", horizontal=True, vertical_alignment="center", gap="small"):
        filtro = st.segmented_control("Filtrar", _FILTROS, key="op_filtro", default="Todas", label_visibility="collapsed",
                                      on_change=_reiniciar_pagina) or "Todas"
        orden_txt = st.selectbox("Ordenar", list(op.ORDENES.values()), key="op_orden", label_visibility="collapsed",
                                 on_change=_reiniciar_pagina)
    orden = next(k for k, v in op.ORDENES.items() if v == orden_txt)
    estrellas = None if filtro == "Todas" else int(filtro[0])
    lista = op.ordenar(todas, orden, estrellas)
    if not lista:
        msg = ("Aún no hay opiniones. ¡Sé el primero en contarnos qué te parece ScoreLine!" if not todas
               else f"No hay opiniones de {estrellas} estrella{'s' if estrellas != 1 else ''}.")
        st.markdown(f'<div class="op-vacio">{msg}</div>', unsafe_allow_html=True)
        return
    n = st.session_state.get("op_n", POR_PAGINA)
    for o in lista[:n]:
        mia = bool(email) and o.get("email", "").lower() == email
        with st.container(key=f"op_it_{o['id']}", horizontal=True, gap="small"):
            st.markdown(opinion_html(o, mia, admin), unsafe_allow_html=True)
            if admin and not mia:
                with st.popover("Eliminar", icon=":material/delete:", key=f"op_del_{o['id']}",
                                help="Eliminar esta opinión (administrador)"):
                    st.markdown(f'<p class="op-confirma">¿Eliminar la opinión de <b>{_esc(o.get("nombre") or "Usuario")}'
                                '</b>? No se puede deshacer.</p>', unsafe_allow_html=True)
                    st.button("Sí, eliminar", key=f"op_si_{o['id']}", type="primary", use_container_width=True,
                              on_click=_eliminar, args=(o["id"], email, True, False))
    if len(lista) > n:
        st.button(f"Ver más opiniones ({len(lista) - n})", key="op_mas", on_click=_ver_mas, use_container_width=True)


@st.fragment
def _contenido() -> None:
    aviso = st.session_state.pop("op_aviso", None)
    if aviso:
        st.toast(aviso[0], icon=aviso[1])
    usr = auth.usuario_actual() if auth.esta_autenticado() else None
    email = str((usr or {}).get("email") or "").lower() or None
    admin = auth.es_admin()
    try:
        todas = op.listar()
    except Exception:  # noqa: BLE001
        todas = []
    if admin:
        st.markdown('<div class="op-admin"><b>Modo administrador</b> · Puedes eliminar cualquier opinión con el botón '
                    '«Eliminar» de su tarjeta. Se pide confirmación y no se puede deshacer.</div>', unsafe_allow_html=True)
    izq, der = st.columns([1, 1.55], gap="large")
    with izq:
        with st.container(key="op_resumen"):
            st.markdown(resumen_html(op.resumen(todas)), unsafe_allow_html=True)
        _formulario(usr)
    with der:
        _lista(todas, email, admin)


def render() -> None:
    st.markdown(tema.cabecera_html("Opiniones", "Lo que dicen quienes usan ScoreLine. Puntúa la app y déjanos tu "
                                   "comentario: lo leemos todo."), unsafe_allow_html=True)
    _contenido()
