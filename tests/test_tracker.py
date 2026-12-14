# -*- coding: utf-8 -*-
"""
Pruebas de los cálculos y filtros del tracker GPS (Fase 2).
Correr desde la raíz del proyecto:  python -m unittest discover -s tests -v
No requiere Kivy ni plyer instalados (core es Python puro).
"""
import unittest

from core.gps_provider import simulated_route
from core.tracker import ACEPTADO, Tracker, haversine_m

LAT0, LON0 = -34.900000, -57.950000
STEP_100M = 0.001  # ~111,19 m de latitud


def _tracker():
    t = Tracker()
    t.start(1000.0)
    assert t.on_location(LAT0, LON0, 1000.0, accuracy_m=5.0) == ACEPTADO
    return t


class TestHaversine(unittest.TestCase):
    def test_mismo_punto(self):
        self.assertEqual(haversine_m(LAT0, LON0, LAT0, LON0), 0.0)

    def test_un_grado_de_latitud(self):
        d = haversine_m(0.0, 0.0, 1.0, 0.0)
        self.assertAlmostEqual(d, 111194.93, delta=1.0)

    def test_un_grado_de_longitud_en_ecuador(self):
        d = haversine_m(0.0, 0.0, 0.0, 1.0)
        self.assertAlmostEqual(d, 111194.93, delta=1.0)


class TestMetricas(unittest.TestCase):
    def test_distancia_tiempo_ritmo_calorias_y_maxima(self):
        t = _tracker()
        for i in range(1, 11):
            r = t.on_location(LAT0 + i * STEP_100M, LON0,
                              1000.0 + i * 30.0, accuracy_m=5.0)
            self.assertEqual(r, ACEPTADO)
        snap = t.snapshot(1300.0, weight_kg=70.0)
        self.assertAlmostEqual(snap["distance_m"], 1111.95, delta=0.5)
        self.assertAlmostEqual(snap["elapsed_s"], 300.0)
        self.assertAlmostEqual(snap["max_speed_mps"], 3.7065, delta=0.01)
        self.assertAlmostEqual(snap["current_speed_mps"], 3.7065, delta=0.01)
        # 5 min en 1,112 km -> 4,50 min/km
        self.assertAlmostEqual(snap["pace_min_per_km"], 4.497, delta=0.01)
        # 70 kg x 1,112 km x 1,05 = 81,7 kcal
        self.assertAlmostEqual(snap["calories_kcal"], 81.7, delta=0.2)
        # Sin peso indicado se usa el default de 70 kg.
        self.assertAlmostEqual(t.calories_kcal(None), 81.7, delta=0.2)


class TestFiltros(unittest.TestCase):
    def test_precision_mayor_a_20m_se_ignora(self):
        t = _tracker()
        r = t.on_location(LAT0 + STEP_100M, LON0, 1010.0, accuracy_m=25.0)
        self.assertEqual(r, "ignorado_precision")
        self.assertEqual(t.distance_m, 0.0)
        self.assertEqual(t.last_accuracy_m, 25.0)  # igual queda para la señal

    def test_salto_mayor_a_12ms_se_ignora_y_no_mueve_el_ancla(self):
        t = _tracker()
        r = t.on_location(LAT0 + 0.010, LON0, 1010.0, accuracy_m=5.0)
        self.assertEqual(r, "ignorado_salto")
        # El siguiente punto válido se mide desde el ancla original.
        r = t.on_location(LAT0 + 0.0002, LON0, 1020.0, accuracy_m=5.0)
        self.assertEqual(r, ACEPTADO)
        self.assertAlmostEqual(t.distance_m, 22.24, delta=0.1)

    def test_ruido_quieto_por_segmento_corto(self):
        t = _tracker()
        # ~1 m desde el ancla: ruido estando quieto.
        r = t.on_location(LAT0 + 0.000009, LON0, 1010.0, accuracy_m=5.0)
        self.assertEqual(r, "ignorado_quieto")
        self.assertEqual(t.distance_m, 0.0)
        # ~3 m desde el ancla (acumulado): recién ahí se suma.
        r = t.on_location(LAT0 + 0.000027, LON0, 1020.0, accuracy_m=5.0)
        self.assertEqual(r, ACEPTADO)
        self.assertAlmostEqual(t.distance_m, 3.0, delta=0.1)

    def test_quieto_segun_velocidad_reportada(self):
        t = _tracker()
        r = t.on_location(LAT0 + 0.000045, LON0, 1010.0,
                          speed_mps=0.2, accuracy_m=5.0)
        self.assertEqual(r, "ignorado_quieto")
        self.assertEqual(t.distance_m, 0.0)


class TestPausaYFinal(unittest.TestCase):
    def test_pausa_excluye_tiempo_y_reancla(self):
        t = Tracker()
        t.start(0.0)
        self.assertEqual(t.on_location(LAT0, LON0, 0.0, accuracy_m=5.0), ACEPTADO)
        self.assertEqual(
            t.on_location(LAT0 + STEP_100M, LON0, 10.0, accuracy_m=5.0), ACEPTADO)
        dist_antes = t.distance_m
        t.pause(20.0)
        # Pausado: toda lectura se ignora por estado.
        r = t.on_location(LAT0 + 0.002, LON0, 30.0, accuracy_m=5.0)
        self.assertEqual(r, "ignorado_estado")
        t.resume(40.0)
        # Tras reanudar, el primer punto es ancla nueva: no suma el salto.
        self.assertEqual(
            t.on_location(LAT0 + 0.002, LON0, 50.0, accuracy_m=5.0), ACEPTADO)
        self.assertAlmostEqual(t.distance_m, dist_antes)
        t.finish(60.0)
        snap = t.snapshot(60.0)
        self.assertEqual(snap["state"], "finished")
        # Activo: 0-20 + 40-60 = 40 s (la pausa de 20 s no cuenta).
        self.assertAlmostEqual(snap["elapsed_s"], 40.0)


class TestSimulacion(unittest.TestCase):
    def test_la_ruta_simulada_suma_distancia(self):
        t = Tracker()
        t.start(0.0)
        for i, (lat, lon, speed, acc) in enumerate(simulated_route()):
            if i >= 30:
                break
            r = t.on_location(lat, lon, float(i), speed_mps=speed,
                              accuracy_m=acc)
            self.assertEqual(r, ACEPTADO)
        self.assertEqual(len(t.route), 30)
        self.assertTrue(75.0 < t.distance_m < 88.0, t.distance_m)


if __name__ == "__main__":
    unittest.main()
