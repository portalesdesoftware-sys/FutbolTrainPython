# -*- coding: utf-8 -*-
"""
Pruebas de historial y estadísticas (Fase 4): series diarias, resúmenes
semanal/mensual, récords, meta semanal, conversión de sesiones legacy
y registro de sesiones ricas en ProgressStore.
Correr desde la raíz:  python -m unittest discover -s tests -v
"""
import tempfile
import unittest
from datetime import date, datetime

from core.stats import (build_history, daily_series, goal_progress,
                        month_summary, records_summary, week_summary)
from core.storage import ProgressStore

HOY = date(2026, 12, 9)  # miércoles; semana ISO: lun 7 - dom 13 dic 2026


def S(fecha, dist=1000.0, elapsed=600.0, max_speed=3.0, route=None,
      source="gps", sid=""):
    return {"id": sid, "date": fecha, "finished_at": None,
            "distance_m": dist, "elapsed_s": elapsed,
            "avg_speed_mps": (dist / elapsed if elapsed else 0.0),
            "max_speed_mps": max_speed, "route": route or [],
            "source": source}


class TestSeriesYResumenes(unittest.TestCase):
    def test_serie_7_dias_con_ceros(self):
        hist = [S("2026-12-07", 1000.0), S("2026-12-07", 500.0),
                S("2026-12-09", 2000.0)]
        serie = daily_series(hist, HOY, 7)
        self.assertEqual(len(serie), 7)
        self.assertEqual(serie[0]["date"], "2026-12-03")
        self.assertEqual(serie[0]["distance_m"], 0.0)
        self.assertEqual(serie[4]["distance_m"], 1500.0)
        self.assertEqual(serie[4]["sessions"], 2)
        self.assertEqual(serie[6]["date"], "2026-12-09")
        self.assertEqual(serie[6]["distance_m"], 2000.0)

    def test_resumen_semanal_limites(self):
        hist = [S("2026-12-06", 9999.0),   # domingo anterior: semana previa
                S("2026-12-07", 1000.0),
                S("2026-12-13", 2000.0)]
        resumen = week_summary(hist, HOY)
        self.assertEqual(resumen["start"], "2026-12-07")
        self.assertEqual(resumen["current"]["distance_m"], 3000.0)
        self.assertEqual(resumen["current"]["sessions"], 2)
        self.assertEqual(resumen["previous"]["distance_m"], 9999.0)

    def test_resumen_mensual_limites(self):
        hist = [S("2026-11-30", 700.0), S("2026-12-01", 1000.0),
                S("2026-12-09", 2000.0)]
        resumen = month_summary(hist, HOY)
        self.assertEqual(resumen["current"]["distance_m"], 3000.0)
        self.assertEqual(resumen["previous"]["distance_m"], 700.0)


class TestRecordsYMeta(unittest.TestCase):
    def test_records(self):
        hist = [S("2026-12-07", 3000.0, elapsed=1200.0, max_speed=3.0),
                S("2026-12-07", 2500.0, elapsed=600.0, max_speed=4.5),
                S("2026-12-08", 4000.0, elapsed=900.0, max_speed=2.0)]
        r = records_summary(hist)
        self.assertEqual(r["best_distance"]["value"], 4000.0)
        self.assertEqual(r["best_distance"]["date"], "2026-12-08")
        # Mejor día por suma: el 7 (3000+2500) supera a la sesión suelta.
        self.assertEqual(r["best_day"]["value_m"], 5500.0)
        self.assertEqual(r["best_day"]["date"], "2026-12-07")
        self.assertEqual(r["longest"]["value"], 1200.0)
        self.assertEqual(r["max_speed"]["value"], 4.5)

    def test_records_vacio(self):
        r = records_summary([])
        self.assertTrue(all(v is None for v in r.values()))

    def test_meta_semanal(self):
        hist = [S("2026-12-08", 2500.0)]
        meta = goal_progress({"weekly_goal_m": 10000.0}, hist, HOY)
        self.assertAlmostEqual(meta["fraction"], 0.25)
        self.assertFalse(meta["complete"])
        # Sin clave guardada rige el default de 10 km.
        self.assertEqual(goal_progress({}, hist, HOY)["goal_m"], 10000.0)


class TestHistorialLegacy(unittest.TestCase):
    def test_solo_log_se_convierte(self):
        data = {"gps_sessions_log": [
            {"date": "2026-12-01", "distance_m": 1000.0, "elapsed_s": 600.0},
            {"date": "2026-12-02", "distance_m": 2000.0, "elapsed_s": 900.0}]}
        hist = build_history(data)
        self.assertEqual(len(hist), 2)
        self.assertTrue(all(s["source"] == "legacy" for s in hist))
        self.assertEqual(hist[0]["distance_m"], 1000.0)

    def test_mixto_no_duplica(self):
        data = {
            "gps_sessions_log": [
                {"date": "2026-12-05", "distance_m": 1000.0, "elapsed_s": 600.0},
                {"date": "2026-12-06", "distance_m": 1000.0, "elapsed_s": 600.0},
                {"date": "2026-12-09", "distance_m": 3000.0, "elapsed_s": 600.0}],
            "sessions": [S("2026-12-09", 3000.0, sid="s3")],
        }
        hist = build_history(data)
        self.assertEqual([s["date"] for s in hist],
                         ["2026-12-05", "2026-12-06", "2026-12-09"])
        self.assertEqual(hist[-1]["id"], "s3")


class TestRegistroRico(unittest.TestCase):
    def test_sesion_con_ruta_velocidades_y_fecha(self):
        store = ProgressStore(tempfile.mkdtemp() + "/progress.json")
        route = [(-34.9 + i * 0.00001, -57.95) for i in range(2500)]
        ts = datetime(2026, 12, 7, 10, 0, 0).timestamp()
        xp, _titulos = store.add_gps_session(
            5000.0, 1800.0, session_id="s1", max_speed_mps=3.5,
            route=route, source="gps", finished_at=ts)
        self.assertEqual(xp, 50 + 30)
        (sesion,) = store.data["sessions"]
        self.assertEqual(sesion["date"], "2026-12-07")
        self.assertAlmostEqual(sesion["avg_speed_mps"], 5000.0 / 1800.0)
        self.assertEqual(sesion["max_speed_mps"], 3.5)
        self.assertLessEqual(len(sesion["route"]), 2000)
        self.assertEqual(sesion["route"][-1],
                         [route[-1][0], route[-1][1]])

    def test_meta_semanal_validacion(self):
        store = ProgressStore(tempfile.mkdtemp() + "/progress.json")
        self.assertTrue(store.set_weekly_goal_km("12,5"))
        self.assertEqual(store.data["weekly_goal_m"], 12500.0)
        self.assertFalse(store.set_weekly_goal_km("0"))
        self.assertFalse(store.set_weekly_goal_km("300"))
        self.assertEqual(store.data["weekly_goal_m"], 12500.0)


if __name__ == "__main__":
    unittest.main()
