# -*- coding: utf-8 -*-
"""
Progreso local en JSON (core). En Android se guarda en user_data_dir
(persistente entre actualizaciones); en PC junto al proyecto.

COMPATIBILIDAD: el esquema del archivo no cambia respecto de la versión
monolítica, para no perder el progreso ya guardado:
    {
      "completed": {"p-tec-1": true, ...},
      "totalCompleted": int,
      "streak": int,
      "lastDate": "YYYY-MM-DD" | null,
      "byPosition": {"portero": int, ...},
      "player_name": str
    }
"""
import json
import os
import time
from datetime import date, datetime, timedelta

from core.progression import (ACHIEVEMENT_BY_ID, BLOCK_BONUS_XP,
                              DAILY_CATEGORY_BONUS_XP, EXERCISE_INDEX,
                              MISSION_XP, POSITION_BONUS_XP, build_stats,
                              evaluate_achievements, exercise_xp, gps_xp,
                              mission_progress, position_exercise_ids,
                              block_exercise_ids, weekly_missions,
                              weekly_stats)


def _default():
    return {"completed": {}, "totalCompleted": 0, "streak": 0,
            "lastDate": None, "byPosition": {}, "player_name": "Jugador",
            # Fase 2 (aditiva y compatible): peso para estimar calorías.
            # En progress.json viejos esta clave no existe y rige el default.
            "weight_kg": 70.0,
            # Sistema de progresión (aditivo y compatible).
            "xp": 0,
            "awarded_exercises": {},
            "awarded_blocks": {},
            "awarded_positions": {},
            "daily_category_awards": {},
            "award_dates": {},
            "achievements": {},
            "gps_total_distance_m": 0.0,
            "gps_total_time_s": 0.0,
            "gps_sessions": 0,
            "gps_best_distance_m": 0.0,
            "gps_sessions_log": [],
            "gps_finalized_sessions": [],
            "mission_claims": {},
            # Fase 4 (aditivo): historial rico de sesiones y meta semanal.
            "sessions": [],
            "weekly_goal_m": 10000.0,
            # Fase 5 (aditivo): modo oscuro (se aplica al instante).
            "dark_mode": False}



def _parse_fecha(valor):
    try:
        return date.fromisoformat(str(valor))
    except Exception:
        return None


def _thin_route(route, max_points=2000):
    """Sanea y adelgaza la ruta para guardarla (máx. `max_points` puntos)."""
    clean = []
    for pt in (route or []):
        try:
            clean.append([float(pt[0]), float(pt[1])])
        except Exception:
            continue
    if len(clean) <= max_points:
        return clean
    step = -(-len(clean) // max_points)  # ceil
    thinned = clean[::step]
    if thinned[-1] != clean[-1]:
        thinned.append(clean[-1])
    return thinned


class ProgressStore:
    """Almacén del progreso del jugador, con racha que expira sola."""

    def __init__(self, path):
        self.path = path
        self.data = _default()
        # Detalle del último otorgamiento (para mensajes en la UI).
        self.last_award = {"exercise_xp": 0, "bonus_xp": 0, "achievements": []}
        self.load()

    # ---------------------------------------------------------- persistencia
    def load(self):
        try:
            if os.path.exists(self.path):
                with open(self.path, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                self.data.update(saved)
        except Exception:
            self.data = _default()
        # Al abrir la app, una racha de hace más de un día ya no cuenta.
        self._expirar_racha()
        # Migración suave de saves previos al sistema de progresión.
        if self._backfill_awards():
            self._sync_achievements()
            self.save()

    def save(self):
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # ---------------------------------------------------------- racha
    def _expirar_racha(self):
        """
        La racha solo sigue viva si el último entrenamiento fue hoy o ayer.
        Si fue antes (o la fecha es inválida), la racha vuelve a 0 y se
        persiste el cambio. lastDate se conserva como histórico.
        """
        last = self.data.get("lastDate")
        if not last:
            if self.data.get("streak"):
                self.data["streak"] = 0
            return
        parsed = _parse_fecha(last)
        hoy = date.today()
        if parsed is None or parsed < hoy - timedelta(days=1):
            if self.data.get("streak"):
                self.data["streak"] = 0
                self.save()

    def refresh_streak(self):
        """Recomputa la racha vigente (para llamarlo al entrar a una pantalla)."""
        self._expirar_racha()
        return int(self.data.get("streak", 0) or 0)

    # ---------------------------------------------------------- ejercicios
    def is_completed(self, exercise_id):
        return bool(self.data.get("completed", {}).get(exercise_id))

    def toggle(self, exercise_id, position_key):
        completed = self.data.setdefault("completed", {})
        now_done = not completed.get(exercise_id)
        if now_done:
            completed[exercise_id] = True
        else:
            completed.pop(exercise_id, None)

        self.last_award = {"exercise_xp": 0, "bonus_xp": 0, "achievements": []}

        if now_done:
            hoy = date.today()
            last = self.data.get("lastDate")
            if last == hoy.isoformat():
                pass  # misma racha de hoy
            elif last and _parse_fecha(last) == hoy - timedelta(days=1):
                self.data["streak"] = int(self.data.get("streak", 0) or 0) + 1
            else:
                self.data["streak"] = 1
            self.data["lastDate"] = hoy.isoformat()

            # XP anti-repetición: solo la primera vez de cada ejercicio,
            # más bonus por variedad (categoría nueva hoy, bloque y
            # posición completados por primera vez). Desmarcar no quita XP
            # ni permite farmear volviendo a marcar.
            awarded = self.data.setdefault("awarded_exercises", {})
            if exercise_id not in awarded:
                hoy_iso = hoy.isoformat()
                base = exercise_xp(exercise_id)
                bonus = 0
                awarded[exercise_id] = True
                self.data.setdefault("award_dates", {})[exercise_id] = hoy_iso
                ex = EXERCISE_INDEX.get(exercise_id)
                if ex:
                    category = ex["category"]
                    daily = self.data.setdefault("daily_category_awards", {})
                    cats_today = daily.setdefault(hoy_iso, [])
                    if category not in cats_today:
                        cats_today.append(category)
                        bonus += DAILY_CATEGORY_BONUS_XP
                    block_ids = block_exercise_ids(position_key, category)
                    block_key = "%s:%s" % (position_key, category)
                    awarded_blocks = self.data.setdefault("awarded_blocks", {})
                    if (block_ids and block_key not in awarded_blocks
                            and all(completed.get(i) for i in block_ids)):
                        awarded_blocks[block_key] = hoy_iso
                        bonus += BLOCK_BONUS_XP
                    pos_ids = position_exercise_ids(position_key)
                    awarded_positions = self.data.setdefault(
                        "awarded_positions", {})
                    if (pos_ids and position_key not in awarded_positions
                            and all(completed.get(i) for i in pos_ids)):
                        awarded_positions[position_key] = hoy_iso
                        bonus += POSITION_BONUS_XP
                self.data["xp"] = int(self.data.get("xp", 0) or 0) + base + bonus
                self.last_award = {"exercise_xp": base, "bonus_xp": bonus,
                                   "achievements": []}

        # Conteo por posición según el prefijo del id (p-, d-, m-, dl-).
        prefix = {"portero": "p-", "defensa": "d-",
                  "centrocampista": "m-", "delantero": "dl-"}.get(position_key, "")
        by_pos = self.data.setdefault("byPosition", {})
        by_pos[position_key] = sum(1 for k in completed if k.startswith(prefix))

        self.data["totalCompleted"] = len(completed)
        titles = self._sync_achievements()
        if titles:
            self.last_award["achievements"] = titles
        self.save()
        return now_done

    # ---------------------------------------------------------- progresión
    def _backfill_awards(self):
        """
        Migración suave: ejercicios ya completados en saves viejos cuentan
        para el XP (con su fecha = lastDate si existe) y los bonus de
        bloque/posición ya logrados quedan marcados, sin doble conteo.
        """
        completed = self.data.get("completed", {}) or {}
        awarded = self.data.setdefault("awarded_exercises", {})
        changed = False
        for eid in list(completed.keys()):
            if eid not in awarded:
                awarded[eid] = True
                self.data["xp"] = int(self.data.get("xp", 0) or 0) \
                    + exercise_xp(eid)
                if self.data.get("lastDate"):
                    self.data.setdefault("award_dates", {})[eid] = \
                        self.data["lastDate"]
                changed = True
        awarded_blocks = self.data.setdefault("awarded_blocks", {})
        awarded_positions = self.data.setdefault("awarded_positions", {})
        for pos_key in ("portero", "defensa", "centrocampista", "delantero"):
            pos_ids = position_exercise_ids(pos_key)
            for category in ("calentamiento", "tecnica", "tactica",
                             "fisico", "enfriamiento"):
                bkey = "%s:%s" % (pos_key, category)
                bids = block_exercise_ids(pos_key, category)
                if (bids and bkey not in awarded_blocks
                        and all(completed.get(i) for i in bids)):
                    awarded_blocks[bkey] = self.data.get("lastDate") or \
                        date.today().isoformat()
                    self.data["xp"] = int(self.data.get("xp", 0) or 0) \
                        + BLOCK_BONUS_XP
                    changed = True
            if (pos_ids and pos_key not in awarded_positions
                    and all(completed.get(i) for i in pos_ids)):
                awarded_positions[pos_key] = self.data.get("lastDate") or \
                    date.today().isoformat()
                self.data["xp"] = int(self.data.get("xp", 0) or 0) \
                    + POSITION_BONUS_XP
                changed = True
        return changed

    def _sync_achievements(self):
        stats = build_stats(self.data)
        new_ids = evaluate_achievements(stats, self.data.get("achievements", {}))
        if not new_ids:
            return []
        ach = self.data.setdefault("achievements", {})
        hoy = date.today().isoformat()
        titles = []
        for aid in new_ids:
            ach[aid] = hoy
            titles.append(ACHIEVEMENT_BY_ID.get(aid, (None, aid))[1])
        return titles

    def sync_progression(self):
        """Expira la racha, desbloquea logros que correspondan y guarda."""
        self._expirar_racha()
        titles = self._sync_achievements()
        if titles:
            self.save()
        return titles

    def claim_mission(self, mission_instance_id):
        """
        Reclama la recompensa de una misión semanal completada.
        Devuelve (ok, xp_otorgado, titulos_de_logros_nuevos).
        """
        missions = {m["instance_id"]: m
                    for m in weekly_missions(date.today())}
        mission = missions.get(mission_instance_id)
        claims = self.data.setdefault("mission_claims", {})
        if not mission or mission_instance_id in claims:
            return (False, 0, [])
        stats = weekly_stats(self.data, date.today())
        _cur, _tgt, complete = mission_progress(mission, stats)
        if not complete:
            return (False, 0, [])
        claims[mission_instance_id] = date.today().isoformat()
        self.data["xp"] = int(self.data.get("xp", 0) or 0) + MISSION_XP
        titles = self._sync_achievements()
        self.save()
        return (True, MISSION_XP, titles)

    def add_gps_session(self, distance_m, elapsed_s, session_id=None,
                        max_speed_mps=0.0, route=None, source="gps",
                        finished_at=None):
        """
        Registra una sesión GPS finalizada: totales, mejor distancia,
        XP por distancia/tiempo y logros. Devuelve (xp, titulos_nuevos).

        Con session_id (Fase 3) es idempotente: si esa sesión ya fue
        finalizada (por el servicio o por recuperación al volver a la
        app), no vuelve a sumar nada.
        """
        try:
            dist = float(distance_m)
            elapsed = float(elapsed_s)
        except (TypeError, ValueError):
            return (0, [])
        if dist < 0 or elapsed <= 0:
            return (0, [])
        finalized = self.data.setdefault("gps_finalized_sessions", [])
        if session_id and session_id in finalized:
            return (0, [])
        xp = gps_xp(dist, elapsed)
        self.data["xp"] = int(self.data.get("xp", 0) or 0) + xp
        self.data["gps_total_distance_m"] = float(
            self.data.get("gps_total_distance_m", 0) or 0) + dist
        self.data["gps_total_time_s"] = float(
            self.data.get("gps_total_time_s", 0) or 0) + elapsed
        self.data["gps_sessions"] = int(self.data.get("gps_sessions", 0) or 0) + 1
        self.data["gps_best_distance_m"] = max(
            float(self.data.get("gps_best_distance_m", 0) or 0), dist)
        self.data.setdefault("gps_sessions_log", []).append({
            "date": date.today().isoformat(),
            "distance_m": dist,
            "elapsed_s": elapsed,
        })
        if session_id:
            finalized.append(session_id)
        # Historial rico (Fase 4): fecha, velocidades y ruta de la sesión.
        try:
            finished_ts = float(finished_at) if finished_at else time.time()
            fecha_iso = datetime.fromtimestamp(finished_ts).date().isoformat()
        except Exception:
            finished_ts = time.time()
            fecha_iso = date.today().isoformat()
        self.data.setdefault("sessions", []).append({
            "id": session_id or ("local-%s" % time.time_ns()),
            "date": fecha_iso,
            "finished_at": finished_ts,
            "distance_m": dist,
            "elapsed_s": elapsed,
            "avg_speed_mps": (dist / elapsed if elapsed > 0 else 0.0),
            "max_speed_mps": float(max_speed_mps or 0),
            "route": _thin_route(route),
            "source": source or "gps",
        })
        titles = self._sync_achievements()
        self.save()
        return (xp, titles)

    def set_dark_mode(self, on):
        """Modo oscuro de la interfaz (persistente)."""
        self.data["dark_mode"] = bool(on)
        self.save()
        return True

    def set_weekly_goal_m(self, meters):
        """Meta semanal de distancia en metros (válido: 1 a 200 km)."""
        try:
            m = float(str(meters).replace(",", "."))
        except (TypeError, ValueError):
            return False
        if not (1000.0 <= m <= 200000.0):
            return False
        self.data["weekly_goal_m"] = m
        self.save()
        return True

    def set_weekly_goal_km(self, km):
        try:
            return self.set_weekly_goal_m(float(str(km).replace(",", ".")) * 1000.0)
        except (TypeError, ValueError):
            return False

    def reset(self):
        name = self.data.get("player_name", "Jugador")
        self.data = _default()
        self.data["player_name"] = name
        self.save()

    def set_name(self, name):
        self.data["player_name"] = name.strip() or "Jugador"
        self.save()

    def set_weight(self, weight_kg):
        """Guarda el peso del perfil (kg) para el cálculo de calorías."""
        try:
            w = float(str(weight_kg).replace(",", "."))
        except (TypeError, ValueError):
            return False
        if not (20.0 <= w <= 300.0):
            return False
        self.data["weight_kg"] = w
        self.save()
        return True
