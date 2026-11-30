"""Nombres y descripciones de las secciones del menú para una experiencia profesional y comercial."""
INICIO = "🏠 Inicio"
VIVO = "🔴 En vivo"
NBA = "🏀 NBA"
FUTBOL = "⚽ Fútbol"
DIAGNOSTICO = "🛠️ Diagnóstico"

# Submenú «Estadísticas» del menú lateral (app.py): el grupo elegido, que leen nba_panel.py y football.py.
# El tenis no tiene equipos: siempre va en Jugadores.
EST_GRUPO = "sl_est_grupo"
EST_EQUIPOS, EST_JUGADORES = "Equipos", "Jugadores"

# Textos profesionales y de alto impacto para la barra de navegación lateral.
DESCRIPCIONES = {
    INICIO: "Radar central, métricas clave del día y accesos rápidos.",
    VIVO: "Marcadores en tiempo real con actualización automática segundo a segundo.",
    NBA: "Líneas de Las Vegas, simulador Monte Carlo, rachas y rendimiento de atletas.",
    FUTBOL: "Probabilidades Poisson, goles esperados (xG), corners, tarjetas y cuotas sin margen.",
    DIAGNOSTICO: "Monitor de salud, latencia y conexiones con servidores de datos oficiales.",
}