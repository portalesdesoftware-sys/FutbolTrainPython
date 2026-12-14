# -*- coding: utf-8 -*-
"""
Prueba de integración del servicio GPS (Fase 3) en modo simulado:
levanta service/gps_main.py como subproceso con una carpeta de datos
temporal, le manda start/pause/resume/finish por gps_command.json y
verifica gps_live.json + progress.json (sin duplicar al finalizar).
Correr desde la raíz:  python -m unittest discover -s tests -v
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

from core.live_session import read_snapshot, write_command
from core.storage import ProgressStore

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _esperar_snapshot(data_dir, predicado, timeout=20.0):
    fin = time.time() + timeout
    while time.time() < fin:
        snap = read_snapshot(data_dir)
        if snap and predicado(snap):
            return snap
        time.sleep(0.2)
    raise AssertionError("timeout esperando el snapshot; último: %r"
                         % (read_snapshot(data_dir),))


class TestServicioIpc(unittest.TestCase):
    def test_ciclo_completo_simulado(self):
        tmp = tempfile.mkdtemp()
        proc = subprocess.Popen(
            [sys.executable, os.path.join(ROOT, "service", "gps_main.py"), tmp],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True)
        try:
            sid = "test-session-1"
            write_command(tmp, "start", sid)
            snap = _esperar_snapshot(
                tmp, lambda s: s.get("state") == "recording"
                and s.get("distance_m", 0) > 0)
            self.assertEqual(snap["session_id"], sid)
            self.assertTrue(snap["simulated"])

            write_command(tmp, "pause", sid)
            _esperar_snapshot(tmp, lambda s: s.get("state") == "paused")

            write_command(tmp, "resume", sid)
            _esperar_snapshot(tmp, lambda s: s.get("state") == "recording")

            write_command(tmp, "finish", sid)
            salida = proc.stdout.read() if proc.stdout else ""
            rc = proc.wait(timeout=20)
            self.assertEqual(rc, 0, salida)

            snap = read_snapshot(tmp)
            self.assertEqual(snap["state"], "finished")
            self.assertEqual(snap["session_id"], sid)
            # XP según la fórmula (sesión simulada brevísima: puede dar 0)
            esperado = int(snap["distance_m"] // 100) + int(snap["elapsed_s"] // 60)
            self.assertEqual(snap["xp_awarded"], esperado)
            self.assertIn("Sobre ruedas", snap["achievement_titles"])

            with open(os.path.join(tmp, "progress.json"),
                      encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["gps_sessions"], 1)
            self.assertGreater(data["gps_total_distance_m"], 0)
            self.assertIn(sid, data["gps_finalized_sessions"])

            # Idempotencia: finalizar la misma sesión otra vez no suma.
            store = ProgressStore(os.path.join(tmp, "progress.json"))
            xp2, _ = store.add_gps_session(1000.0, 600.0, session_id=sid)
            self.assertEqual(xp2, 0)
            self.assertEqual(store.data["gps_sessions"], 1)
        finally:
            if proc.poll() is None:
                proc.kill()


if __name__ == "__main__":
    unittest.main()
