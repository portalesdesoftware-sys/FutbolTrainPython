# -*- coding: utf-8 -*-
"""
Servicio GPS en segundo plano (Fase 3) - proceso :service_gps de p4a.

Lo ejecuta la clase Java ServiceGps (generada en buildozer.spec con
`services = gps:service/gps_main.py:foreground`): el sistema lo mantiene
como servicio en primer plano con notificación mientras este script
siga corriendo, y al volver este script, Java hace stopSelf().

Contrato con la actividad de Kivy (archivos en user_data_dir):
- gps_command.json : comandos de la UI {id, action, session_id, at}.
- gps_live.json    : snapshot en vivo que publica este servicio.
- progress.json    : lo escribe SOLO este servicio al finalizar
                     (vía ProgressStore.add_gps_session, idempotente
                     por session_id), nunca la UI mientras graba.

La carpeta de datos llega por la variable de entorno
PYTHON_SERVICE_ARGUMENT (la que setea PythonService.nativeStart en
p4a) o, en PC/pruebas, como primer argumento:  python service/gps_main.py <dir>
"""
import os
import queue
import sys
import time

_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)

from core.gps_provider import PlyerProvider, is_android, simulated_route
from core.live_session import read_command, write_snapshot
from core.storage import ProgressStore
from core.tracker import Tracker


def _data_dir():
    arg = os.environ.get("PYTHON_SERVICE_ARGUMENT") or ""
    if not arg and len(sys.argv) > 1:
        arg = sys.argv[1]
    return arg or _root


def _status_text(args):
    if not args:
        return ""
    detail = str(args[1]) if len(args) > 1 else ""
    if args[0] == "provider-disabled":
        return "GPS desactivado en el sistema"
    if "temporarily-unavailable" in detail:
        return "GPS temporalmente no disponible"
    if "out-of-service" in detail:
        return "Sin servicio GPS (¿bajo techo?)"
    if "available" in detail:
        return "GPS disponible, buscando señal…"
    return "GPS: %s" % detail


def main():
    data_dir = _data_dir()
    os.makedirs(data_dir, exist_ok=True)
    store = ProgressStore(os.path.join(data_dir, "progress.json"))
    tracker = Tracker()

    loc_queue = queue.Queue()
    status = {"text": ""}
    session = {"id": ""}
    state = {"last_cmd_id": None, "finalized": False, "last_write": 0.0}

    def on_location(point):
        loc_queue.put(("loc", point))

    def on_status(args):
        loc_queue.put(("status", args))

    provider = None
    use_sim = False
    sim_iter = None
    if is_android():
        provider = PlyerProvider(on_location, on_status)
        if not provider.start():
            use_sim = True
            sim_iter = simulated_route()
            status["text"] = "Simulación (el GPS real no arrancó)"
    else:
        use_sim = True
        sim_iter = simulated_route()
        status["text"] = "Simulación en PC (sin GPS real)"

    def make_snapshot(extra=None):
        now = time.time()
        snap = tracker.snapshot(now, store.data.get("weight_kg", 70.0))
        snap["session_id"] = session["id"]
        snap["updated_at"] = now
        snap["status_text"] = status["text"]
        snap["simulated"] = use_sim
        if extra:
            snap.update(extra)
        try:
            write_snapshot(data_dir, snap)
            state["last_write"] = time.monotonic()
        except Exception:
            pass  # un fallo de escritura no debe matar el servicio
        return snap

    make_snapshot()
    next_sim_at = time.monotonic()
    finished = False

    try:
        while not finished:
            # 1) Comandos de la UI (deduplicados por id).
            cmd = read_command(data_dir)
            if cmd and cmd.get("id") != state["last_cmd_id"]:
                state["last_cmd_id"] = cmd.get("id")
                action = cmd.get("action")
                if cmd.get("session_id"):
                    session["id"] = cmd["session_id"]
                now = time.time()
                if action == "start":
                    tracker.start(now)
                    state["finalized"] = False
                    make_snapshot()
                elif action == "pause":
                    tracker.pause(now)
                    make_snapshot()
                elif action == "resume":
                    tracker.resume(now)
                    make_snapshot()
                elif action == "finish":
                    if not state["finalized"]:
                        snap = tracker.snapshot(
                            now, store.data.get("weight_kg", 70.0))
                        xp, titulos = (0, [])
                        if snap["distance_m"] > 0:
                            xp, titulos = store.add_gps_session(
                                snap["distance_m"], snap["elapsed_s"],
                                session_id=session["id"] or None,
                                max_speed_mps=snap["max_speed_mps"],
                                route=snap["route"], source="gps",
                                finished_at=now)
                        state["finalized"] = True
                        tracker.finish(now)
                        make_snapshot({
                            "xp_awarded": xp,
                            "achievement_titles": titulos,
                        })
                    finished = True
                    break

            # 2) Lecturas GPS encoladas por plyer (otro hilo).
            try:
                while True:
                    kind, payload = loc_queue.get_nowait()
                    if kind == "status":
                        status["text"] = _status_text(payload)
                        make_snapshot()
                    else:
                        tracker.on_location(
                            payload["lat"], payload["lon"], time.time(),
                            speed_mps=payload.get("speed_mps"),
                            accuracy_m=payload.get("accuracy_m"))
                        make_snapshot()
            except queue.Empty:
                pass

            # 3) Simulación (PC o fallback sin GPS real).
            if (use_sim and tracker.state == "recording"
                    and time.monotonic() >= next_sim_at):
                next_sim_at = time.monotonic() + 1.0
                try:
                    lat, lon, speed, accuracy = next(sim_iter)
                except StopIteration:
                    pass
                else:
                    tracker.on_location(lat, lon, time.time(),
                                        speed_mps=speed,
                                        accuracy_m=accuracy)
                    make_snapshot()

            # 4) Latido: refresca el snapshot aunque no haya puntos.
            if (tracker.state in ("recording", "paused")
                    and time.monotonic() - state["last_write"] > 5.0):
                make_snapshot()

            time.sleep(0.05)
    finally:
        if provider is not None:
            provider.stop()


if __name__ == "__main__":
    main()
