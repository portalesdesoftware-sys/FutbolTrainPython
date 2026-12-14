# -*- coding: utf-8 -*-
"""
Sistema de progresión real de FutbolTrain (core, sin Kivy).

- XP permanente: se gana al completar un ejercicio por primera vez
  (no se descuenta si se desmarca, y no se duplica al volver a marcarlo)
  y al finalizar una sesión GPS (distancia + tiempo activo).
- Nivel: curva creciente. Para subir de nivel N a N+1 hacen falta
  80 + (N-1)*40 XP (80, 120, 160, ...).
- Rangos por nivel: Principiante -> Élite.
- Logros: se desbloquean por condiciones reales sobre los datos
  guardados (ejercicios, posiciones completas, racha vigente y GPS).

Todo se deriva de los datos persistidos en progress.json (claves nuevas
aditivas: xp, awarded_exercises, gps_total_*, gps_sessions,
gps_best_distance_m, achievements), así que es compatible con saves viejos.
"""
from datetime import date as _date

from core.trainings import TRAININGS_BY_POSITION

# XP por categoría de ejercicio completado por primera vez.
EXERCISE_XP = {
    "calentamiento": 10,
    "tecnica": 20,
    "tactica": 25,
    "fisico": 20,
    "enfriamiento": 5,
}

# Índice id de ejercicio -> ejercicio (para saber cuánto XP da cada uno).
EXERCISE_INDEX = {
    ex["id"]: ex
    for blocks in TRAININGS_BY_POSITION.values()
    for block in blocks
    for ex in block["exercises"]
}

# Índice id de ejercicio -> posición a la que pertenece.
EXERCISE_POSITION = {
    ex["id"]: pos_key
    for pos_key, blocks in TRAININGS_BY_POSITION.items()
    for block in blocks
    for ex in block["exercises"]
}

# Bonus de variedad anti-grindeo (no repetitivo): nada de farmear lo mismo.
BLOCK_BONUS_XP = 50           # al completar por primera vez un bloque entero
POSITION_BONUS_XP = 100       # al completar por primera vez una posición
DAILY_CATEGORY_BONUS_XP = 10  # primera vez de cada categoría en el día
MISSION_XP = 40               # recompensa por misión semanal reclamada


def block_exercise_ids(position_key, category):
    """Ids de los ejercicios del bloque de esa categoría en esa posición."""
    for block in TRAININGS_BY_POSITION.get(position_key, []):
        if block["exercises"] and block["exercises"][0]["category"] == category:
            return [e["id"] for e in block["exercises"]]
    return []


def position_exercise_ids(position_key):
    return [e["id"] for b in TRAININGS_BY_POSITION.get(position_key, [])
            for e in b["exercises"]]

TOTAL_EXERCISES = len(EXERCISE_INDEX)  # 54 en los datos actuales

# Rangos: (nivel mínimo, nombre)
RANKS = [
    (15, "Élite"),
    (10, "Experto"),
    (7, "Avanzado"),
    (4, "Regular"),
    (2, "Aprendiz"),
    (1, "Principiante"),
]


def exercise_xp(exercise_id):
    ex = EXERCISE_INDEX.get(exercise_id)
    if not ex:
        return 0
    return EXERCISE_XP.get(ex["category"], 10)


def gps_xp(distance_m, elapsed_s):
    """XP de una sesión GPS: 1 XP cada 100 m + 1 XP por minuto activo."""
    try:
        return int(float(distance_m) // 100) + int(float(elapsed_s) // 60)
    except (TypeError, ValueError):
        return 0


def xp_to_next(level):
    """XP necesaria para subir del nivel indicado al siguiente."""
    return 80 + (max(int(level), 1) - 1) * 40


def level_for_xp(xp):
    """
    Devuelve (nivel, xp_en_el_nivel, xp_para_subir_al_siguiente).
    Ej.: xp=0 -> (1, 0, 80); xp=80 -> (2, 0, 120); xp=200 -> (3, 0, 160).
    """
    xp = max(int(xp or 0), 0)
    level = 1
    remaining = xp
    while remaining >= xp_to_next(level):
        remaining -= xp_to_next(level)
        level += 1
    return level, remaining, xp_to_next(level)


def rank_for_level(level):
    for min_level, name in RANKS:
        if level >= min_level:
            return name
    return "Principiante"


def build_stats(data):
    """
    Estadísticas derivadas de `data` (el dict de progress.json), con
    defaults para claves ausentes en saves viejos. La racha se toma de
    data["streak"]: quien llama debe refrescarla antes (storage lo hace).
    """
    completed = data.get("completed", {}) or {}
    by_position = {}
    for key, blocks in TRAININGS_BY_POSITION.items():
        ids = [e["id"] for b in blocks for e in b["exercises"]]
        by_position[key] = {
            "done": sum(1 for i in ids if completed.get(i)),
            "total": len(ids),
            "complete": bool(ids) and all(completed.get(i) for i in ids),
        }
    blocks_complete = False
    for blocks in TRAININGS_BY_POSITION.values():
        for block in blocks:
            ids = [e["id"] for e in block["exercises"]]
            if ids and all(completed.get(i) for i in ids):
                blocks_complete = True
    return {
        "total_completed": len(completed),
        "by_position": by_position,
        "block_complete": blocks_complete,
        "streak": int(data.get("streak", 0) or 0),
        "gps_sessions": int(data.get("gps_sessions", 0) or 0),
        "gps_total_distance_m": float(data.get("gps_total_distance_m", 0) or 0),
        "gps_best_distance_m": float(data.get("gps_best_distance_m", 0) or 0),
    }


def _pos_complete(stats, key):
    return bool(stats["by_position"].get(key, {}).get("complete"))


# Logros: (id, título, descripción, símbolo, condición(stats) -> bool)
ACHIEVEMENTS = [
    ("primer_entrenamiento", "Primer paso", "Completa tu primer ejercicio.", "★",
     lambda s: s["total_completed"] >= 1),
    ("diez_ejercicios", "Constancia", "Completa 10 ejercicios.", "●",
     lambda s: s["total_completed"] >= 10),
    ("veinticinco_ejercicios", "En ritmo", "Completa 25 ejercicios.", "●",
     lambda s: s["total_completed"] >= 25),
    ("todos_los_ejercicios", "Plan completo", "Completa los %d ejercicios." % TOTAL_EXERCISES,
     "★", lambda s: s["total_completed"] >= TOTAL_EXERCISES),
    ("bloque_completo", "Bloque completo", "Termina un bloque entero de una posición.", "◆",
     lambda s: s["block_complete"]),
    ("posicion_portero", "Muro", "Completa todos los ejercicios de Portero.", "◆",
     lambda s: _pos_complete(s, "portero")),
    ("posicion_defensa", "Central con oficio", "Completa todos los ejercicios de Defensa.", "◆",
     lambda s: _pos_complete(s, "defensa")),
    ("posicion_centrocampista", "Motor", "Completa todos los ejercicios de Centrocampista.", "◆",
     lambda s: _pos_complete(s, "centrocampista")),
    ("posicion_delantero", "Goleador", "Completa todos los ejercicios de Delantero.", "◆",
     lambda s: _pos_complete(s, "delantero")),
    ("racha_3", "Racha de 3 días", "Entrena 3 días seguidos.", "▲",
     lambda s: s["streak"] >= 3),
    ("racha_7", "Semana perfecta", "Entrena 7 días seguidos.", "▲",
     lambda s: s["streak"] >= 7),
    ("gps_primera_sesion", "Sobre ruedas", "Registra tu primera sesión GPS.", "●",
     lambda s: s["gps_sessions"] >= 1),
    ("gps_sesion_5km", "Fondo de 5 km", "Recorre 5 km en una sola sesión GPS.", "●",
     lambda s: s["gps_best_distance_m"] >= 5000),
    ("gps_10km", "10 km acumulados", "Suma 10 km con el tracker GPS.", "★",
     lambda s: s["gps_total_distance_m"] >= 10000),
    ("gps_50km", "50 km acumulados", "Suma 50 km con el tracker GPS.", "★",
     lambda s: s["gps_total_distance_m"] >= 50000),
]

ACHIEVEMENT_BY_ID = {a[0]: a for a in ACHIEVEMENTS}


def evaluate_achievements(stats, already_unlocked):
    """Devuelve la lista de ids de logros nuevos (no desbloqueados aún)."""
    already = set(already_unlocked or {})
    return [a[0] for a in ACHIEVEMENTS
            if a[0] not in already and a[4](stats)]


# ---------------------------------------------------------------- misiones
# Rotación semanal determinista: con el número de semana ISO se eligen
# siempre 3 misiones distintas del pool, y cambian cada semana. Nada de
# repetir la misma misión dos semanas seguidas por construcción modular
# (pool de 11, offsets 0/4/8).
MISSION_POOL = [
    {"id": "ejercicios", "title": "Semana en marcha",
     "desc": "Completa 5 ejercicios esta semana.",
     "metric": "exercises_this_week", "target": 5},
    {"id": "tecnica", "title": "Fútbol fino",
     "desc": "Completa 2 ejercicios de Técnica esta semana.",
     "metric": "tecnica_this_week", "target": 2},
    {"id": "fisico", "title": "Motor y potencia",
     "desc": "Completa 1 ejercicio de Físico esta semana.",
     "metric": "fisico_this_week", "target": 1},
    {"id": "enfriamiento", "title": "Cierre prolijo",
     "desc": "Completa 2 ejercicios de Enfriamiento esta semana.",
     "metric": "enfriamiento_this_week", "target": 2},
    {"id": "calentamiento", "title": "Entrada en calor",
     "desc": "Completa 2 ejercicios de Calentamiento esta semana.",
     "metric": "calentamiento_this_week", "target": 2},
    {"id": "tactica", "title": "Lectura de partido",
     "desc": "Completa 1 ejercicio de Táctica esta semana.",
     "metric": "tactica_this_week", "target": 1},
    {"id": "posiciones", "title": "Jugador completo",
     "desc": "Entrena en 2 posiciones distintas esta semana.",
     "metric": "distinct_positions_this_week", "target": 2},
    {"id": "dias", "title": "Constancia semanal",
     "desc": "Entrena en 3 días distintos esta semana.",
     "metric": "distinct_days_this_week", "target": 3},
    {"id": "variedad", "title": "Caja de herramientas",
     "desc": "Completa ejercicios de 3 categorías distintas esta semana.",
     "metric": "distinct_categories_this_week", "target": 3},
    {"id": "gps_distancia", "title": "Kilómetros GPS",
     "desc": "Registra 2 km con el tracker GPS esta semana.",
     "metric": "gps_distance_this_week", "target": 2000},
    {"id": "gps_sesion", "title": "Salida con GPS",
     "desc": "Haz 1 sesión con el tracker GPS esta semana.",
     "metric": "gps_sessions_this_week", "target": 1},
]


def _parse_date(value):
    try:
        return _date.fromisoformat(str(value))
    except Exception:
        return None


def weekly_missions(today=None):
    """Las 3 misiones de la semana ISO indicada (determinista)."""
    today = today or _date.today()
    iso = today.isocalendar()
    year, week = iso[0], iso[1]
    start = year * 53 + week
    missions = []
    for offset in (0, 4, 8):
        tpl = MISSION_POOL[(start + offset) % len(MISSION_POOL)]
        missions.append({
            "id": tpl["id"],
            "instance_id": "%s-%d-W%02d" % (tpl["id"], year, week),
            "title": tpl["title"],
            "desc": tpl["desc"],
            "metric": tpl["metric"],
            "target": tpl["target"],
            "reward_xp": MISSION_XP,
        })
    return missions


def weekly_stats(data, today=None):
    """
    Métricas de la semana ISO actual, desde award_dates (primera vez de
    cada ejercicio) y gps_sessions_log (sesiones cerradas del tracker).
    """
    today = today or _date.today()
    week_key = today.isocalendar()[:2]

    def _same_week(date_str):
        d = _parse_date(date_str)
        return d is not None and d.isocalendar()[:2] == week_key

    award_dates = data.get("award_dates", {}) or {}
    week_exercises = [eid for eid, ds in award_dates.items() if _same_week(ds)]
    categories = set()
    positions = set()
    days = set()
    counts = {"calentamiento": 0, "tecnica": 0, "tactica": 0,
              "fisico": 0, "enfriamiento": 0}
    for eid in week_exercises:
        ex = EXERCISE_INDEX.get(eid)
        if ex:
            counts[ex["category"]] = counts.get(ex["category"], 0) + 1
            categories.add(ex["category"])
        if EXERCISE_POSITION.get(eid):
            positions.add(EXERCISE_POSITION[eid])
        days.add(award_dates[eid])

    gps_log = [e for e in (data.get("gps_sessions_log", []) or [])
               if _same_week(e.get("date"))]
    gps_distance = sum(float(e.get("distance_m", 0) or 0) for e in gps_log)
    for e in gps_log:
        if e.get("date"):
            days.add(e["date"])

    return {
        "exercises_this_week": len(week_exercises),
        "calentamiento_this_week": counts["calentamiento"],
        "tecnica_this_week": counts["tecnica"],
        "tactica_this_week": counts["tactica"],
        "fisico_this_week": counts["fisico"],
        "enfriamiento_this_week": counts["enfriamiento"],
        "distinct_positions_this_week": len(positions),
        "distinct_days_this_week": len(days),
        "distinct_categories_this_week": len(categories),
        "gps_distance_this_week": gps_distance,
        "gps_sessions_this_week": len(gps_log),
    }


def mission_progress(mission, stats):
    """(actual, objetivo, completa?) para una misión ya instanciada."""
    current = stats.get(mission["metric"], 0)
    target = mission["target"]
    return current, target, current >= target
