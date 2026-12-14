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
from datetime import date, timedelta


def _default():
    return {"completed": {}, "totalCompleted": 0, "streak": 0,
            "lastDate": None, "byPosition": {}, "player_name": "Jugador"}


def _parse_fecha(valor):
    try:
        return date.fromisoformat(str(valor))
    except Exception:
        return None


class ProgressStore:
    """Almacén del progreso del jugador, con racha que expira sola."""

    def __init__(self, path):
        self.path = path
        self.data = _default()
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

        # Conteo por posición según el prefijo del id (p-, d-, m-, dl-).
        prefix = {"portero": "p-", "defensa": "d-",
                  "centrocampista": "m-", "delantero": "dl-"}.get(position_key, "")
        by_pos = self.data.setdefault("byPosition", {})
        by_pos[position_key] = sum(1 for k in completed if k.startswith(prefix))

        self.data["totalCompleted"] = len(completed)
        self.save()
        return now_done

    def reset(self):
        name = self.data.get("player_name", "Jugador")
        self.data = _default()
        self.data["player_name"] = name
        self.save()

    def set_name(self, name):
        self.data["player_name"] = name.strip() or "Jugador"
        self.save()
