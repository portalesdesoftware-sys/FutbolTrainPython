# -*- coding: utf-8 -*-
"""
IPC por archivos entre la actividad de Kivy y el servicio GPS en
segundo plano (Fase 3). Carpeta de datos compartida (user_data_dir):

- gps_command.json : la UI escribe comandos {id, action, session_id, at}.
                     action in {"start", "pause", "resume", "finish"}.
- gps_live.json    : el servicio escribe el snapshot en vivo (métricas,
                     ruta, estado) con escritura atómica (tmp + replace).

Un único escritor por archivo: la UI nunca escribe el snapshot y el
servicio nunca ejecuta comandos viejos (deduplica por `id`).
"""
import json
import os
import time

COMMAND_FILE = "gps_command.json"
SNAPSHOT_FILE = "gps_live.json"


def _path(data_dir, name):
    return os.path.join(data_dir, name)


def write_json_atomic(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    # En Windows, reemplazar un archivo abierto por el otro proceso puede
    # dar PermissionError transitorio: reintentar antes de rendirse.
    for _ in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.05)
    os.replace(tmp, path)


def write_command(data_dir, action, session_id=""):
    cmd = {
        "id": time.time_ns(),
        "action": action,
        "session_id": session_id,
        "at": time.time(),
    }
    write_json_atomic(_path(data_dir, COMMAND_FILE), cmd)
    return cmd


def read_command(data_dir):
    try:
        with open(_path(data_dir, COMMAND_FILE), "r", encoding="utf-8") as f:
            cmd = json.load(f)
        return cmd if isinstance(cmd, dict) else None
    except Exception:
        return None


def write_snapshot(data_dir, snapshot):
    write_json_atomic(_path(data_dir, SNAPSHOT_FILE), snapshot)


def read_snapshot(data_dir):
    try:
        with open(_path(data_dir, SNAPSHOT_FILE), "r", encoding="utf-8") as f:
            snap = json.load(f)
        return snap if isinstance(snap, dict) else None
    except Exception:
        return None
