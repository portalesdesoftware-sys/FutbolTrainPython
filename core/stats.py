# -*- coding: utf-8 -*-
"""
Estadísticas e historial de sesiones GPS (core, sin Kivy): puros y
testeables. Trabaja sobre las sesiones guardadas en progress.json.

Cada sesión registrada desde la Fase 4 tiene la forma:
    {
      "id": str, "date": "YYYY-MM-DD", "finished_at": epoch,
      "distance_m": float, "elapsed_s": float,
      "avg_speed_mps": float, "max_speed_mps": float,
      "route": [[lat, lon], ...], "source": "gps" | "simulado_pc"
    }
Las sesiones anteriores (Fase 2/3) solo dejaron en gps_sessions_log
{date, distance_m, elapsed_s}: build_history() las convierte a
sesiones mínimas para que el historial no empiece de cero.
"""
from datetime import date, timedelta

DEFAULT_WEEKLY_GOAL_M = 10000.0


def _parse_date(value):
    try:
        return date.fromisoformat(str(value))
    except Exception:
        return None


def session_date(session):
    """Fecha (date) de una sesión: campo date o derivada de finished_at."""
    d = _parse_date(session.get("date"))
    if d:
        return d
    ts = session.get("finished_at")
    if ts:
        try:
            from datetime import datetime
            return datetime.fromtimestamp(float(ts)).date()
        except Exception:
            return None
    return None


def _normalize(session):
    dist = float(session.get("distance_m", 0) or 0)
    elapsed = float(session.get("elapsed_s", 0) or 0)
    max_speed = float(session.get("max_speed_mps", 0) or 0)
    avg = session.get("avg_speed_mps")
    if avg is None:
        avg = dist / elapsed if elapsed > 0 else 0.0
    return {
        "id": session.get("id") or "",
        "date": session.get("date") or "",
        "finished_at": session.get("finished_at"),
        "distance_m": dist,
        "elapsed_s": elapsed,
        "avg_speed_mps": float(avg or 0),
        "max_speed_mps": max_speed,
        "route": session.get("route") or [],
        "source": session.get("source", "gps"),
    }


def build_history(data):
    """
    Historial completo y ordenado (antiguo -> reciente):
    sesiones ricas de data["sessions"] más, si el log liviano tiene más
    entradas que sesiones ricas (registros previos a la Fase 4), las
    primeras entradas del log convertidas a sesiones mínimas.
    """
    rich = [_normalize(s) for s in (data.get("sessions", []) or [])
            if isinstance(s, dict)]
    log = [e for e in (data.get("gps_sessions_log", []) or [])
           if isinstance(e, dict)]
    legacy = []
    if len(log) > len(rich):
        for entry in log[:len(log) - len(rich)]:
            legacy.append(_normalize({
                "date": entry.get("date", ""),
                "distance_m": entry.get("distance_m", 0),
                "elapsed_s": entry.get("elapsed_s", 0),
                "source": "legacy",
            }))
    history = legacy + rich
    history.sort(key=lambda s: (s["date"] or "", float(s["finished_at"] or 0)))
    return history


def _sum_range(history, start, end):
    dist = 0.0
    elapsed = 0.0
    count = 0
    for s in history:
        d = session_date(s)
        if d and start <= d <= end:
            dist += s["distance_m"]
            elapsed += s["elapsed_s"]
            count += 1
    return {"distance_m": dist, "elapsed_s": elapsed, "sessions": count}


def daily_series(history, end_date, days=7):
    """Serie diaria (con ceros) de los últimos `days` días hasta end_date."""
    by_date = {}
    for s in history:
        d = session_date(s)
        if d is None:
            continue
        key = d.isoformat()
        cur = by_date.setdefault(
            key, {"date": key, "distance_m": 0.0, "elapsed_s": 0.0, "sessions": 0})
        cur["distance_m"] += s["distance_m"]
        cur["elapsed_s"] += s["elapsed_s"]
        cur["sessions"] += 1
    series = []
    for offset in range(days - 1, -1, -1):
        day = end_date - timedelta(days=offset)
        key = day.isoformat()
        series.append(by_date.get(key, {"date": key, "distance_m": 0.0,
                                        "elapsed_s": 0.0, "sessions": 0}))
    return series


def week_summary(history, today=None):
    """Semana ISO actual (lun-dom) y la anterior."""
    today = today or date.today()
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    return {
        "current": _sum_range(history, monday, sunday),
        "previous": _sum_range(history, monday - timedelta(days=7),
                               monday - timedelta(days=1)),
        "start": monday.isoformat(),
        "end": sunday.isoformat(),
    }


def month_summary(history, today=None):
    """Mes calendario actual y el anterior."""
    today = today or date.today()
    first = today.replace(day=1)
    if first.month == 12:
        next_first = first.replace(year=first.year + 1, month=1)
    else:
        next_first = first.replace(month=first.month + 1)
    last = next_first - timedelta(days=1)
    prev_last = first - timedelta(days=1)
    prev_first = prev_last.replace(day=1)
    return {
        "current": _sum_range(history, first, last),
        "previous": _sum_range(history, prev_first, prev_last),
        "start": first.isoformat(),
        "end": last.isoformat(),
    }


def records_summary(history):
    """Récords: mejor distancia por sesión, mejor día, mayor tiempo y velocidad máxima."""
    if not history:
        return {"best_distance": None, "best_day": None,
                "longest": None, "max_speed": None}

    def _ref(s, value):
        return {"value": value, "date": s.get("date", ""),
                "session_id": s.get("id", "")}

    best_distance = max(history, key=lambda s: s["distance_m"])
    longest = max(history, key=lambda s: s["elapsed_s"])
    fastest = max(history, key=lambda s: s["max_speed_mps"])

    by_day = {}
    for s in history:
        d = session_date(s)
        if d:
            by_day[d] = by_day.get(d, 0.0) + s["distance_m"]
    best_day_date, best_day_m = max(by_day.items(), key=lambda kv: kv[1])

    return {
        "best_distance": _ref(best_distance, best_distance["distance_m"]),
        "best_day": {"value_m": best_day_m, "date": best_day_date.isoformat()},
        "longest": _ref(longest, longest["elapsed_s"]),
        "max_speed": _ref(fastest, fastest["max_speed_mps"]),
    }


def goal_progress(data, history, today=None):
    """Progreso de la meta semanal de distancia (metros)."""
    today = today or date.today()
    try:
        goal = float(data.get("weekly_goal_m", DEFAULT_WEEKLY_GOAL_M) or 0)
    except (TypeError, ValueError):
        goal = 0.0
    if goal <= 0:
        goal = DEFAULT_WEEKLY_GOAL_M
    week = week_summary(history, today)
    current = week["current"]["distance_m"]
    return {
        "goal_m": goal,
        "current_m": current,
        "fraction": (current / goal) if goal > 0 else 0.0,
        "complete": current >= goal,
        "sessions_this_week": week["current"]["sessions"],
    }
