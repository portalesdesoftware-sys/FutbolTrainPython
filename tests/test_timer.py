# -*- coding: utf-8 -*-
"""
Pruebas del temporizador de series/descanso (Fase 5, core puro) y de la
persistencia del modo oscuro en ProgressStore.
Correr desde la raíz:  python -m unittest discover -s tests -v
"""
import json
import os
import tempfile
import unittest

from core.storage import ProgressStore
from core.timer import (TimerSession, parse_rest_seconds, parse_work_seconds)


class TestTimer(unittest.TestCase):
    def test_flujo_completo_2_series(self):
        t = TimerSession(work_s=40, rest_s=10, total_series=2)
        snap = t.snapshot(0)
        self.assertEqual(snap["state"], "idle")
        self.assertEqual(snap["remaining_s"], 40.0)

        t.start(0.0)
        snap = t.snapshot(15.0)
        self.assertEqual((snap["phase"], snap["series"]), ("work", 1))
        self.assertAlmostEqual(snap["remaining_s"], 25.0)
        self.assertAlmostEqual(snap["progress"], 15.0 / 40.0)

        self.assertEqual(t.tick(40.0), ["rest_start"])
        snap = t.snapshot(45.0)
        self.assertEqual(snap["phase"], "rest")
        self.assertAlmostEqual(snap["remaining_s"], 5.0)

        self.assertEqual(t.tick(50.0), ["work_start"])
        snap = t.snapshot(50.0)
        self.assertEqual((snap["phase"], snap["series"]), ("work", 2))

        self.assertEqual(t.tick(90.0), ["finished"])
        snap = t.snapshot(90.0)
        self.assertEqual(snap["state"], "finished")
        self.assertEqual(snap["progress"], 1.0)

    def test_pausa_congela_el_restante(self):
        t = TimerSession(work_s=40, rest_s=10, total_series=3)
        t.start(0.0)
        t.pause(10.0)
        snap = t.snapshot(999.0)  # el tiempo no corre en pausa
        self.assertEqual(snap["state"], "paused")
        self.assertAlmostEqual(snap["remaining_s"], 30.0)
        t.resume(100.0)
        snap = t.snapshot(110.0)
        self.assertAlmostEqual(snap["remaining_s"], 20.0)

    def test_saltar_fases(self):
        t = TimerSession(work_s=40, rest_s=10, total_series=2)
        t.start(0.0)
        self.assertEqual(t.skip(5.0), "rest_start")
        self.assertEqual(t.snapshot(5.0)["phase"], "rest")
        self.assertEqual(t.skip(6.0), "work_start")
        self.assertEqual(t.snapshot(6.0)["series"], 2)
        self.assertEqual(t.skip(7.0), "finished")

    def test_tick_tardio_avanza_varias_fases(self):
        t = TimerSession(work_s=10, rest_s=10, total_series=3)
        t.start(0.0)
        events = t.tick(35.0)  # trabajo+descanso+trabajo ya pasaron
        self.assertEqual(events, ["rest_start", "work_start", "rest_start"])
        snap = t.snapshot(35.0)
        self.assertEqual(snap["phase"], "rest")
        self.assertEqual(snap["series"], 2)


class TestPresets(unittest.TestCase):
    def test_parse_descanso(self):
        self.assertEqual(parse_rest_seconds("90s"), 90.0)
        self.assertEqual(parse_rest_seconds("2 min"), 120.0)
        self.assertEqual(parse_rest_seconds("-"), 60.0)
        self.assertEqual(parse_rest_seconds(""), 60.0)

    def test_parse_trabajo(self):
        self.assertEqual(parse_work_seconds("10 minutos"), 600.0)
        self.assertEqual(parse_work_seconds("30 segundos"), 30.0)
        self.assertEqual(parse_work_seconds("10 repeticiones"), 20.0)
        self.assertEqual(parse_work_seconds("sin datos"), 40.0)


class TestModoOscuro(unittest.TestCase):
    def test_default_y_persistencia(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "progress.json")
        s = ProgressStore(path)
        self.assertFalse(s.data["dark_mode"])
        self.assertTrue(s.set_dark_mode(True))
        s2 = ProgressStore(path)
        self.assertTrue(s2.data["dark_mode"])

    def test_save_viejo_sin_clave_no_se_rompe(self):
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, "progress.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"completed": {"p-cal-1": True}, "streak": 0,
                       "lastDate": None, "player_name": "Ana"}, f)
        s = ProgressStore(path)
        self.assertFalse(s.data["dark_mode"])
        self.assertEqual(s.data["player_name"], "Ana")


if __name__ == "__main__":
    unittest.main()
