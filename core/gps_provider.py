# -*- coding: utf-8 -*-
"""
Proveedores de ubicación para el tracker (Fase 2).

- En Android: plyer.gps (API verificada en plyer 2.1.0:
  gps.configure(on_location=..., on_status=...), gps.start(minTime=1000,
  minDistance=1), gps.stop(). El callback de Android recibe kwargs:
  lat, lon, speed (m/s), bearing, altitude, accuracy (m).
  Ojo: la propia doc de plyer advierte que los callbacks pueden llegar
  desde otro hilo; la pantalla los pasa al hilo principal con Clock
  antes de tocar widgets o el tracker.

- En PC (y cualquier no-Android): ruta SIMULADA determinista, para que
  la app abra y se pueda probar el tracker sin GPS real. La pantalla la
  alimenta con Clock cada 1 s.
"""
import math
import sys


def is_android():
    """True corriendo dentro del APK (Kivy en Android pone platform android)."""
    return sys.platform.startswith("android")


# --------------------------------------------------------------- simulación
def simulated_route(step_m=2.8, speed_mps=2.8, accuracy_m=5.0):
    """
    Generador infinito de puntos simulados: un circuito rectangular de
    140x140 m a ritmo de trote suave. Cada punto es una tupla
    (lat, lon, speed_mps, accuracy_m). El paso de 2,8 m supera el filtro
    de ruido (2 m) del Tracker, como un GPS real en movimiento.
    """
    lat0, lon0 = -34.900000, -57.950000
    corners_m = [(0.0, 0.0), (0.0, 140.0), (140.0, 140.0), (140.0, 0.0),
                 (0.0, 0.0)]
    # Puntos del circuito (este, norte) en metros, cada step_m.
    loop = []
    for (x1, y1), (x2, y2) in zip(corners_m, corners_m[1:]):
        seg_len = math.hypot(x2 - x1, y2 - y1)
        n = max(int(seg_len / step_m), 1)
        for i in range(n):
            frac = i / float(n)
            loop.append((x1 + (x2 - x1) * frac, y1 + (y2 - y1) * frac))
    cos_lat = math.cos(math.radians(lat0))
    idx = 0
    while True:
        east_m, north_m = loop[idx % len(loop)]
        idx += 1
        lat = lat0 + north_m / 111320.0
        lon = lon0 + east_m / (111320.0 * cos_lat)
        yield (lat, lon, speed_mps, accuracy_m)


# --------------------------------------------------------------- plyer
class PlyerProvider:
    """
    Envuelve plyer.gps normalizando cada lectura a un dict:
    {"lat": float, "lon": float, "speed_mps": float|None,
     "accuracy_m": float|None}

    on_location(point_dict) y on_status(args_tuple) son callbacks de la
    pantalla; pueden ejecutarse en un hilo que no es el principal.
    """

    def __init__(self, on_location, on_status=None):
        self._on_location = on_location
        self._on_status = on_status
        self._started = False

    def start(self):
        """Configura e inicia el GPS. Devuelve False si plyer no está."""
        if self._started:
            return True
        try:
            from plyer import gps
        except Exception:
            return False

        def _loc(**kwargs):
            lat = kwargs.get("lat")
            lon = kwargs.get("lon")
            if lat is None or lon is None:
                return
            self._on_location({
                "lat": float(lat),
                "lon": float(lon),
                "speed_mps": kwargs.get("speed"),
                "accuracy_m": kwargs.get("accuracy"),
            })

        def _status(*args):
            if self._on_status is not None:
                self._on_status(args)

        try:
            gps.configure(on_location=_loc, on_status=_status)
            gps.start(minTime=1000, minDistance=1)
        except Exception:
            return False
        self._started = True
        return True

    def stop(self):
        if not self._started:
            return
        self._started = False
        try:
            from plyer import gps
            gps.stop()
        except Exception:
            pass
