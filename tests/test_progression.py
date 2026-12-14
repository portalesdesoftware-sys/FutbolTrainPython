# -*- coding: utf-8 -*-
"""
Pruebas del sistema de progresión real: curva de niveles, XP sin
doble conteo (anti-grindeo), bonus de variedad, misiones semanales
rotativas y logros por condiciones reales.
Correr desde la raíz:  python -m unittest discover -s tests -v
"""
import json
import os
import tempfile
import unittest
from datetime import date, timedelta

from core.progression import (evaluate_achievements, exercise_xp, gps_xp,
                              level_for_xp, mission_progress, rank_for_level,
                              weekly_missions, weekly_stats)
from core.storage import ProgressStore


def _store(payload=None):
    folder = tempfile.mkdtemp()
    path = os.path.join(folder, "progress.json")
    if payload is not None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f)
    return ProgressStore(path)


class TestNiveles(unittest.TestCase):
    def test_curva(self):
        self.assertEqual(level_for_xp(0), (1, 0, 80))
        self.assertEqual(level_for_xp(79), (1, 79, 80))
        self.assertEqual(level_for_xp(80), (2, 0, 120))
        self.assertEqual(level_for_xp(200), (3, 0, 160))

    def test_rangos(self):
        self.assertEqual(rank_for_level(1), "Principiante")
        self.assertEqual(rank_for_level(4), "Regular")
        self.assertEqual(rank_for_level(10), "Experto")
        self.assertEqual(rank_for_level(15), "Élite")

    def test_xp_por_categoria_y_gps(self):
        self.assertEqual(exercise_xp("p-tec-1"), 20)       # técnica
        self.assertEqual(exercise_xp("p-enf-1"), 5)        # enfriamiento
        self.assertEqual(exercise_xp("no-existe"), 0)
        self.assertEqual(gps_xp(1000, 300), 15)            # 10 + 5
        self.assertEqual(gps_xp(99, 59), 0)


class TestXPAntiRepeticion(unittest.TestCase):
    def test_marcar_de_marcando_no_farmea(self):
        s = _store()
        s.toggle("p-tec-1", "portero")
        # 20 (técnica) + 10 (primera técnica del día)
        self.assertEqual(s.data["xp"], 30)
        s.toggle("p-tec-1", "portero")   # desmarca: no quita el XP ganado
        self.assertEqual(s.data["xp"], 30)
        s.toggle("p-tec-1", "portero")   # remarka: no duplica
        self.assertEqual(s.data["xp"], 30)

    def test_bonus_por_categoria_nueva_en_el_dia(self):
        s = _store()
        s.toggle("p-tec-1", "portero")   # 20 + 10 (primera técnica de hoy)
        s.toggle("p-tec-2", "portero")   # 20, sin bonus (misma categoría hoy)
        self.assertEqual(s.data["xp"], 50)

    def test_bonus_por_bloque_completo(self):
        s = _store()
        s.toggle("p-cal-1", "portero")   # 10 + 10 (primera calentamiento hoy)
        s.toggle("p-cal-2", "portero")   # 10
        self.assertEqual(s.data["xp"], 30)
        s.toggle("p-cal-3", "portero")   # 10 + 50 (bloque completo) = 90
        self.assertEqual(s.data["xp"], 90)

    def test_backfill_con_save_viejo(self):
        hoy = date.today().isoformat()
        s = _store({
            "completed": {"p-cal-1": True, "p-cal-2": True, "p-cal-3": True},
            "totalCompleted": 3, "streak": 0, "lastDate": hoy,
            "byPosition": {"portero": 3}, "player_name": "Test"})
        # 3 x 10 de calentamiento + 50 de bloque ya logrado = 80 -> Nivel 2
        self.assertEqual(s.data["xp"], 80)
        self.assertIn("portero:calentamiento", s.data["awarded_blocks"])

    def test_posicion_completa_suma_todo(self):
        s = _store()
        for blocks_pos in ("portero",):
            from core.trainings import TRAININGS_BY_POSITION
            for block in TRAININGS_BY_POSITION[blocks_pos]:
                for ex in block["exercises"]:
                    s.toggle(ex["id"], blocks_pos)
        # base 210 + variedad 5x10 + bloques 5x50 + posición 100 = 610
        self.assertEqual(s.data["xp"], 610)
        self.assertEqual(level_for_xp(s.data["xp"])[0], 5)
        self.assertIn("posicion_portero", s.data["achievements"])
        self.assertIn("bloque_completo", s.data["achievements"])


class TestMisiones(unittest.TestCase):
    def test_rotacion_sin_repetir_en_la_semana(self):
        hoy = date.today()
        misiones = weekly_missions(hoy)
        self.assertEqual(len(misiones), 3)
        self.assertEqual(len({m["instance_id"] for m in misiones}), 3)
        self.assertEqual(len({m["id"] for m in misiones}), 3)
        semana_siguiente = weekly_missions(hoy + timedelta(days=7))
        self.assertNotEqual({m["instance_id"] for m in misiones},
                            {m["instance_id"] for m in semana_siguiente})

    def test_reclamar_una_sola_vez(self):
        s = _store()
        hoy_iso = date.today().isoformat()
        # Sembramos actividad de hoy que cumple varias misiones posibles.
        for eid in ("p-tec-1", "p-tec-2", "p-cal-1", "p-cal-2", "p-fis-1"):
            s.data.setdefault("award_dates", {})[eid] = hoy_iso
            s.data["completed"][eid] = True
        s.data["gps_sessions_log"] = [
            {"date": hoy_iso, "distance_m": 2500.0, "elapsed_s": 900.0}]
        s.data["gps_sessions"] = 1
        s.data["gps_total_distance_m"] = 2500.0

        stats = weekly_stats(s.data, date.today())
        candidatas = [m for m in weekly_missions(date.today())
                      if mission_progress(m, stats)[2]]
        self.assertTrue(candidatas, "ninguna misión disponible para probar")
        mision = candidatas[0]
        xp_antes = int(s.data.get("xp", 0))
        ok, xp, _titulos = s.claim_mission(mision["instance_id"])
        self.assertTrue(ok)
        self.assertEqual(xp, 40)
        self.assertEqual(int(s.data["xp"]), xp_antes + 40)
        # Segunda vez: ya reclamada, no duplica.
        ok2, xp2, _ = s.claim_mission(mision["instance_id"])
        self.assertFalse(ok2)
        self.assertEqual(xp2, 0)


class TestLogrosGPS(unittest.TestCase):
    def test_sesion_gps_otorga_xp_y_logros(self):
        s = _store()
        xp, titulos = s.add_gps_session(6000.0, 1800.0)
        self.assertEqual(xp, 60 + 30)  # 6000 m -> 60, 30 min -> 30
        self.assertEqual(s.data["gps_sessions"], 1)
        self.assertEqual(s.data["gps_best_distance_m"], 6000.0)
        self.assertIn("gps_primera_sesion", s.data["achievements"])
        self.assertIn("gps_sesion_5km", s.data["achievements"])
        self.assertIn("Sobre ruedas", titulos)

    def test_sesion_invalida_no_suma(self):
        s = _store()
        xp, _ = s.add_gps_session(100.0, 0)
        self.assertEqual(xp, 0)
        self.assertEqual(s.data["gps_sessions"], 0)


if __name__ == "__main__":
    unittest.main()
