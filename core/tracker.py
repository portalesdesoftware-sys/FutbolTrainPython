# -*- coding: utf-8 -*-
"""
Tracker de distancia GPS (core, sin Kivy ni plyer): cálculos puros y
filtros, testeables en PC con `python -m unittest discover -s tests`.

Reglas de filtrado (Fase 2):
- Precisión peor que 20 m: lectura ignorada.
- Salto con velocidad implícita mayor que 12 m/s: lectura ignorada y el
  punto ancla NO se mueve (la siguiente lectura válida se mide desde el
  último punto bueno).
- Ruido estando quieto: velocidad reportada < 0,5 m/s, o segmento menor
  que 2 m desde el ancla, se ignora sin mover el ancla (el desplazamiento
  lento real se acumula hasta superar los 2 m y ahí sí se suma).

Calorías estimadas: kcal = peso_kg × distancia_km × 1.05
(constante aproximada de costo energético de carrera por kg y km;
es una estimación, no un cálculo médico).
"""
import math

EARTH_RADIUS_M = 6371000.0
MAX_ACCURACY_M = 20.0
MAX_SPEED_MPS = 12.0
MIN_SEGMENT_M = 2.0
STILL_SPEED_MPS = 0.5
CALORIES_PER_KG_KM = 1.05
DEFAULT_WEIGHT_KG = 70.0

# Resultados posibles de on_location()
ACEPTADO = "aceptado"
IGNORADO_ESTADO = "ignorado_estado"          # no está grabando
IGNORADO_PRECISION = "ignorado_precision"    # accuracy > 20 m
IGNORADO_TIEMPO = "ignorado_tiempo"          # dt <= 0
IGNORADO_SALTO = "ignorado_salto"            # velocidad implícita > 12 m/s
IGNORADO_QUIETO = "ignorado_quieto"          # ruido estando quieto


def haversine_m(lat1, lon1, lat2, lon2):
    """Distancia en metros entre dos puntos (fórmula de Haversine)."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (math.sin(d_phi / 2.0) ** 2
         + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2)
    a = min(max(a, 0.0), 1.0)
    return 2.0 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


class Tracker:
    """
    Estado de una grabación GPS con la app abierta.

    Los timestamps son segundos (time.time() en vivo; valores sintéticos
    en los tests). Estados: "stopped", "recording", "paused", "finished".
    """

    def __init__(self):
        self.state = "stopped"
        self.distance_m = 0.0
        self.current_speed_mps = 0.0
        self.max_speed_mps = 0.0
        self.last_accuracy_m = None
        self.route = []          # [(lat, lon), ...] solo puntos aceptados
        self._last = None        # (lat, lon, timestamp) del último aceptado
        self._segment_start = None
        self._accum_s = 0.0

    # -------------------------------------------------------------- estados
    def start(self, now):
        """(Re)inicia la grabación desde cero."""
        self.state = "recording"
        self.distance_m = 0.0
        self.current_speed_mps = 0.0
        self.max_speed_mps = 0.0
        self.last_accuracy_m = None
        self.route = []
        self._last = None
        self._accum_s = 0.0
        self._segment_start = float(now)

    def pause(self, now):
        if self.state != "recording":
            return
        self._accum_s += max(float(now) - self._segment_start, 0.0)
        self._segment_start = None
        self.current_speed_mps = 0.0
        self.state = "paused"

    def resume(self, now):
        if self.state != "paused":
            return
        self._segment_start = float(now)
        # Tras la pausa no se suma el salto: el próximo punto es ancla nueva.
        self._last = None
        self.current_speed_mps = 0.0
        self.state = "recording"

    def finish(self, now):
        if self.state == "recording" and self._segment_start is not None:
            self._accum_s += max(float(now) - self._segment_start, 0.0)
        self._segment_start = None
        self.current_speed_mps = 0.0
        self.state = "finished"

    # -------------------------------------------------------------- lectura
    def on_location(self, lat, lon, timestamp,
                    speed_mps=None, accuracy_m=None):
        """
        Procesa una lectura GPS. Devuelve uno de los códigos ACEPTADO /
        IGNORADO_* (ver constantes del módulo).
        """
        if self.state != "recording":
            return IGNORADO_ESTADO

        # La precisión se guarda siempre: sirve para mostrar la señal GPS
        # aunque esta lectura concreta se descarte por precisión.
        self.last_accuracy_m = accuracy_m
        if accuracy_m is not None and accuracy_m > MAX_ACCURACY_M:
            return IGNORADO_PRECISION

        lat = float(lat)
        lon = float(lon)
        ts = float(timestamp)

        if self._last is None:
            # Primer punto válido (o primero tras reanudar): solo ancla.
            self._last = (lat, lon, ts)
            self.route.append((lat, lon))
            self.current_speed_mps = float(speed_mps) if speed_mps else 0.0
            return ACEPTADO

        last_lat, last_lon, last_ts = self._last
        dt = ts - last_ts
        if dt <= 0:
            return IGNORADO_TIEMPO

        dist = haversine_m(last_lat, last_lon, lat, lon)
        implied = dist / dt

        if implied > MAX_SPEED_MPS:
            return IGNORADO_SALTO  # el ancla no se mueve

        if speed_mps is not None and float(speed_mps) < STILL_SPEED_MPS:
            return IGNORADO_QUIETO

        if dist < MIN_SEGMENT_M:
            return IGNORADO_QUIETO  # ruido; el ancla tampoco se mueve

        self.distance_m += dist
        self.current_speed_mps = implied
        if implied > self.max_speed_mps:
            self.max_speed_mps = implied
        self._last = (lat, lon, ts)
        self.route.append((lat, lon))
        return ACEPTADO

    # -------------------------------------------------------------- métricas
    def elapsed_s(self, now=None):
        """Tiempo activo (sin contar pausas)."""
        total = self._accum_s
        if self.state == "recording" and self._segment_start is not None:
            if now is None:
                now = self._last[2] if self._last else self._segment_start
            total += max(float(now) - self._segment_start, 0.0)
        return total

    def pace_min_per_km(self, now=None):
        """Ritmo en minutos por km, o None si todavía no hay distancia."""
        if self.distance_m <= 0:
            return None
        return (self.elapsed_s(now) / 60.0) / (self.distance_m / 1000.0)

    def calories_kcal(self, weight_kg=None):
        """Calorías estimadas según el peso (kg) indicado."""
        try:
            w = float(weight_kg)
        except (TypeError, ValueError):
            w = 0.0
        if w <= 0:
            w = DEFAULT_WEIGHT_KG
        return w * (self.distance_m / 1000.0) * CALORIES_PER_KG_KM

    def snapshot(self, now=None, weight_kg=None):
        """Foto de todas las métricas para mostrar en vivo."""
        return {
            "state": self.state,
            "distance_m": self.distance_m,
            "elapsed_s": self.elapsed_s(now),
            "current_speed_mps": self.current_speed_mps,
            "max_speed_mps": self.max_speed_mps,
            "pace_min_per_km": self.pace_min_per_km(now),
            "calories_kcal": self.calories_kcal(weight_kg),
            "last_accuracy_m": self.last_accuracy_m,
            "route": list(self.route),
            # Para que otra pantalla/proceso recompute el tiempo en vivo
            # entre escrituras del snapshot (Fase 3, servicio en segundo plano).
            "segment_start": self._segment_start,
            "accum_s": self._accum_s,
        }
