# -*- coding: utf-8 -*-
"""Progreso local en JSON. En Android guarda en user_data_dir (persistente)."""
import json
import os
from datetime import date, timedelta


def _default():
    return {"completed": {}, "totalCompleted": 0, "streak": 0,
            "lastDate": None, "byPosition": {}, "player_name": "Jugador"}


class ProgressStore:
    def __init__(self, path):
        self.path = path
        self.data = _default()
        self.load()

    def load(self):
        try:
            if os.path.exists(self.path):
                with open(self.path, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                self.data.update(saved)
        except Exception:
            self.data = _default()

    def save(self):
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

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
            today = date.today().isoformat()
            last = self.data.get("lastDate")
            if last == today:
                pass  # misma racha de hoy
            elif last:
                yesterday = (date.today() - timedelta(days=1)).isoformat()
                self.data["streak"] = (self.data.get("streak", 0) + 1) if last == yesterday else 1
            else:
                self.data["streak"] = 1
            self.data["lastDate"] = today

        # conteo por posicion: prefijo del id (p-, d-, m-, dl-)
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
