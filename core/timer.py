# -*- coding: utf-8 -*-
"""
Temporizador de series/descanso (core, sin Kivy): máquina de estados
pura y testeable con timestamps explícitos (en vivo, time.time()).

Flujo: idle -> trabajo -> descanso -> trabajo ... -> terminado.
Pausar congela el tiempo restante; saltar termina la fase actual ya;
los presets desde ejercicios son heurísticas editables en la pantalla
(el usuario ajusta trabajo/descanso/series con +/-).
"""


def _clamp_duracion(valor, defecto):
    try:
        v = float(valor)
    except (TypeError, ValueError):
        v = float(defecto)
    return max(5.0, min(v, 3600.0))


def parse_rest_seconds(rest_str, default=60.0):
    """'90s' -> 90 · '2 min' -> 120 · cualquier otra cosa -> default."""
    if not rest_str:
        return float(default)
    texto = str(rest_str).strip().lower()
    try:
        if texto.endswith("s") and texto[:-1].replace(".", "", 1).isdigit():
            return _clamp_duracion(float(texto[:-1]), default)
        if "min" in texto:
            numero = float(texto.split()[0].replace(",", "."))
            return _clamp_duracion(numero * 60.0, default)
    except Exception:
        return float(default)
    return float(default)


def parse_work_seconds(reps_str, default=40.0):
    """
    Preset de trabajo desde el texto de repeticiones:
    '10 minutos' -> 600 · '30 segundos' -> 30 ·
    '10 repeticiones' -> 2 s por rep (20..120) · otro -> default.
    """
    if not reps_str:
        return float(default)
    texto = str(reps_str).strip().lower()
    try:
        numero = float(texto.split()[0].replace(",", "."))
    except Exception:
        return float(default)
    if "min" in texto:
        return _clamp_duracion(numero * 60.0, default)
    if "seg" in texto:
        return _clamp_duracion(numero, default)
    return max(20.0, min(numero * 2.0, 120.0))


class TimerSession:
    """Sesión de intervalos trabajo/descanso por series."""

    def __init__(self, work_s=40.0, rest_s=60.0, total_series=4):
        self.configure(work_s, rest_s, total_series)

    def configure(self, work_s=40.0, rest_s=60.0, total_series=4):
        self.work_s = _clamp_duracion(work_s, 40.0)
        self.rest_s = _clamp_duracion(rest_s, 60.0)
        try:
            self.total_series = max(1, min(int(total_series), 99))
        except (TypeError, ValueError):
            self.total_series = 4
        self.state = "idle"      # idle | running | paused | finished
        self.phase = None        # "work" | "rest"
        self.series_idx = 0      # 0-based
        self._end_at = None
        self._remaining = None   # para pausa

    # ------------------------------------------------------------ control
    def start(self, now):
        self.state = "running"
        self.phase = "work"
        self.series_idx = 0
        self._remaining = None
        self._end_at = float(now) + self.work_s

    def pause(self, now):
        if self.state != "running":
            return
        self._remaining = max(self._end_at - float(now), 0.0)
        self._end_at = None
        self.state = "paused"

    def resume(self, now):
        if self.state != "paused":
            return
        self._end_at = float(now) + (self._remaining or 0.0)
        self._remaining = None
        self.state = "running"

    def _advance(self, boundary_ts):
        """Avanza una fase usando `boundary_ts` como inicio de la siguiente."""
        if self.phase == "work":
            if self.series_idx >= self.total_series - 1:
                self.state = "finished"
                self.phase = None
                self._end_at = None
                return "finished"
            self.phase = "rest"
            self._end_at = boundary_ts + self.rest_s
            return "rest_start"
        # descanso -> siguiente serie de trabajo
        self.series_idx += 1
        self.phase = "work"
        self._end_at = boundary_ts + self.work_s
        return "work_start"

    def skip(self, now):
        """Termina la fase actual ya (corriendo o en pausa)."""
        if self.state not in ("running", "paused"):
            return None
        event = self._advance(float(now))
        if self.state == "paused" and event != "finished":
            # En pausa, la nueva fase queda con su duración completa.
            self._remaining = self.rest_s if self.phase == "rest" else self.work_s
            self._end_at = None
        return event

    def tick(self, now):
        """Procesa vencimientos hasta `now`. Devuelve eventos ocurridos."""
        events = []
        guard = 0
        while (self.state == "running" and self._end_at is not None
               and float(now) >= self._end_at and guard < 1000):
            guard += 1
            events.append(self._advance(self._end_at))
            if self.state == "finished":
                break
        return events

    # ------------------------------------------------------------ lectura
    def snapshot(self, now=None):
        if self.state == "idle":
            return {
                "state": "idle", "phase": None,
                "series": 1, "total_series": self.total_series,
                "remaining_s": self.work_s, "duration_s": self.work_s,
                "progress": 0.0,
            }
        if self.state == "finished":
            return {
                "state": "finished", "phase": None,
                "series": self.total_series, "total_series": self.total_series,
                "remaining_s": 0.0, "duration_s": self.work_s,
                "progress": 1.0,
            }
        duration = self.work_s if self.phase == "work" else self.rest_s
        if self.state == "paused":
            remaining = self._remaining or 0.0
        else:
            remaining = max(self._end_at - float(now or self._end_at), 0.0)
        progress = 1.0 - (remaining / duration) if duration > 0 else 0.0
        return {
            "state": self.state, "phase": self.phase,
            "series": min(self.series_idx + 1, self.total_series),
            "total_series": self.total_series,
            "remaining_s": remaining, "duration_s": duration,
            "progress": min(max(progress, 0.0), 1.0),
        }
