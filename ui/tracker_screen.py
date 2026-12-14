# -*- coding: utf-8 -*-
"""
Pantalla Tracker GPS.

Fase 2: registro con la app abierta (plyer en Android / simulación en PC).
Fase 3: en Android el registro corre en un servicio en primer plano
(proceso :service_gps de p4a, service/gps_main.py) con notificación;
la pantalla solo envía comandos (gps_command.json) y muestra el
snapshot que publica el servicio (gps_live.json), así sigue midiendo
con la pantalla apagada y no se duplican ni se pierden datos al volver.
"""
import os
import time

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import Screen

from core.gps_provider import PlyerProvider, is_android, simulated_route
from core.live_session import (read_snapshot, write_command, write_snapshot)
from core.tracker import Tracker
from ui.widgets import (ACCENT, DANGER, DANGER_SOFT, MUTED, PRIMARY,
                        PRIMARY_SOFT, SUCCESS, SUCCESS_SOFT, WARNING,
                        WARNING_SOFT, RouteCanvas, RoundedButton,
                        RoundedCard, app, header, mk_label, rgba,
                        screen_root, scroll_content, section_title)

_STATE_LABELS = {
    "stopped": "Detenido",
    "recording": "Registrando",
    "paused": "En pausa",
    "finished": "Finalizado",
}

# Si el snapshot no se actualiza en este lapso, el servicio murió:
# la sesión se recupera una sola vez (dedupe por session_id en storage).
STALE_SNAPSHOT_S = 15.0


def _fmt_distancia(mts):
    if mts < 1000:
        return "%.0f m" % mts
    return "%.2f km" % (mts / 1000.0)


def _fmt_tiempo(segundos):
    total = int(round(segundos))
    h, resto = divmod(total, 3600)
    m, s = divmod(resto, 60)
    if h:
        return "%d:%02d:%02d" % (h, m, s)
    return "%02d:%02d" % (m, s)


def _fmt_ritmo(pace_min_km):
    if not pace_min_km or pace_min_km <= 0:
        return "--:--"
    total = int(round(pace_min_km * 60))
    return "%d:%02d" % (total // 60, total % 60)


def _fmt_peso(w):
    return "%g" % float(w)


class TrackerScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.tracker = Tracker()          # solo se usa en modo PC simulado
        self._provider = None
        self._sim_iter = None
        self._sim_event = None
        self._simulated = False
        self._provider_status_text = ""
        self._wakelock = None
        # Fase 3 (servicio en segundo plano)
        self._service_active = False
        self._session_id = ""
        self._poll_event = None

        root = screen_root()
        root.add_widget(header(
            "Tracker GPS", "Registra tu recorrido (también en segundo plano)",
            on_back=lambda: setattr(self.manager, "current", "home")))
        self.scroll, content = scroll_content()
        self.content = content

        state_card = RoundedCard(orientation="vertical", spacing=dp(4),
                                 padding=(dp(16), dp(14)), size_hint_y=None)
        state_card.bind(minimum_height=state_card.setter("height"))
        self.lbl_state = mk_label("Detenido", size=19, bold=True)
        self.lbl_signal = mk_label("Sin señal todavía", size=13, color=MUTED)
        state_card.add_widget(self.lbl_state)
        state_card.add_widget(self.lbl_signal)
        content.add_widget(state_card)

        content.add_widget(section_title("En vivo"))
        self.vals = {}
        for row_keys in (("distancia", "tiempo"),
                         ("vel_actual", "vel_max"),
                         ("ritmo", "calorias")):
            row = BoxLayout(orientation="horizontal", spacing=dp(10),
                            size_hint_y=None, height=dp(92))
            for key in row_keys:
                tile = RoundedCard(orientation="vertical", spacing=dp(2),
                                   padding=(dp(10), dp(10)), size_hint_y=None)
                strip = RoundedCard(bg=self._accent(key), radius=3, shadow=False,
                                    size_hint=(None, None),
                                    size=(dp(26), dp(5)))
                tile.add_widget(strip)
                tile.add_widget(mk_label(self._caption(key), size=10, bold=True,
                                         color=MUTED))
                val = mk_label("-", size=20, bold=True, halign="center")
                self.vals[key] = val
                tile.add_widget(val)
                row.add_widget(tile)
            content.add_widget(row)

        content.add_widget(section_title("Ruta"))
        route_card = RoundedCard(orientation="vertical",
                                 padding=(dp(8), dp(8)),
                                 size_hint_y=None, height=dp(238))
        self.route_canvas = RouteCanvas(size_hint=(1, 1))
        route_card.add_widget(self.route_canvas)
        content.add_widget(route_card)

        self.lbl_weight = mk_label("", size=12, color=MUTED, halign="center")
        content.add_widget(self.lbl_weight)

        self._btns = {}
        self._btn_styles = {}
        rows = BoxLayout(orientation="vertical", spacing=dp(10),
                         size_hint_y=None)
        for row_keys in (("start", "pause"), ("resume", "finish")):
            brow = BoxLayout(orientation="horizontal", spacing=dp(10),
                             size_hint_y=None, height=dp(54))
            for key in row_keys:
                btn = self._make_action_button(key)
                self._btns[key] = btn
                brow.add_widget(btn)
            rows.add_widget(brow)
        rows.bind(minimum_height=rows.setter("height"))
        content.add_widget(rows)

        self.lbl_msg = mk_label("", size=13, color=MUTED, halign="center")
        content.add_widget(self.lbl_msg)

        root.add_widget(self.scroll)
        self.add_widget(root)
        self._refresh_buttons()

    # ------------------------------------------------------------ construcción
    @staticmethod
    def _caption(key):
        return {
            "distancia": "DISTANCIA",
            "tiempo": "TIEMPO ACTIVO",
            "vel_actual": "VELOCIDAD ACTUAL",
            "vel_max": "VELOCIDAD MÁXIMA",
            "ritmo": "RITMO",
            "calorias": "CALORÍAS ESTIMADAS",
        }[key]

    @staticmethod
    def _accent(key):
        return {
            "distancia": PRIMARY,
            "tiempo": ACCENT,
            "vel_actual": SUCCESS,
            "vel_max": WARNING,
            "ritmo": PRIMARY,
            "calorias": ACCENT,
        }[key]

    def _make_action_button(self, key):
        specs = {
            "start": ("Iniciar", PRIMARY, "#ffffff", self._on_start),
            "pause": ("Pausar", WARNING_SOFT, WARNING, self._on_pause),
            "resume": ("Continuar", SUCCESS_SOFT, SUCCESS, self._on_resume),
            "finish": ("Finalizar", DANGER_SOFT, DANGER, self._on_finish),
        }
        text, bg, fg, handler = specs[key]
        self._btn_styles[key] = (bg, fg)
        btn = RoundedButton(bg=bg, radius=16, text_color=fg, text=text,
                            font_size=sp(15), size_hint=(1, None),
                            height=dp(54))
        btn.bind(on_press=handler)
        return btn

    # ------------------------------------------------------------ datos / rutas
    def _data_dir(self):
        folder = getattr(app(), "user_data_dir", None)
        if folder:
            return folder
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _weight(self):
        try:
            return float(app().store.data.get("weight_kg", 70.0) or 70.0)
        except (TypeError, ValueError):
            return 70.0

    # ------------------------------------------------------------ inicio (permisos)
    def _on_start(self, *a):
        if self._service_active or self.tracker.state in ("recording", "paused"):
            return
        if not is_android():
            self._begin_simulated()
            return
        # Permisos en tiempo de ejecución (API verificada en la receta
        # `android` de p4a v2024.01.21: android.permissions).
        try:
            from android.permissions import (Permission, check_permission,
                                             request_permissions)
        except Exception:
            self._begin_service()
            return
        try:
            granted = (check_permission(Permission.ACCESS_FINE_LOCATION)
                       or check_permission(Permission.ACCESS_COARSE_LOCATION))
        except Exception:
            granted = False
        if granted:
            self._begin_service()
            return
        self.lbl_msg.text = "Pidiendo permisos de ubicación…"
        try:
            request_permissions(
                [Permission.ACCESS_FINE_LOCATION,
                 Permission.ACCESS_COARSE_LOCATION,
                 Permission.POST_NOTIFICATIONS],
                self._on_permission_result)
        except Exception:
            self._begin_service()

    def _on_permission_result(self, permissions, grant_results):
        perms = list(permissions or [])
        results = list(grant_results or [])
        Clock.schedule_once(
            lambda dt: self._handle_permission_result(perms, results))

    def _handle_permission_result(self, permissions, grant_results):
        location_ok = any(
            granted and perm in ("android.permission.ACCESS_FINE_LOCATION",
                                 "android.permission.ACCESS_COARSE_LOCATION")
            for perm, granted in zip(permissions, grant_results))
        if location_ok:
            self._begin_service()
        else:
            self.lbl_msg.text = (
                "Permiso de ubicación denegado. Actívalo en Ajustes > "
                "Aplicaciones > FutbolTrain > Permisos.")
            self._refresh()

    # ------------------------------------------------------------ modo PC simulado
    def _begin_simulated(self):
        now = time.time()
        self.tracker.start(now)
        self._simulated = True
        self._set_keep_screen_on(True)
        self._sim_iter = simulated_route()
        self._sim_event = Clock.schedule_interval(self._sim_tick, 1.0)
        self.lbl_msg.text = "Simulación en PC (sin GPS real): trote de 10 km/h."
        self._refresh(now)

    def _sim_tick(self, dt):
        if self.tracker.state != "recording":
            return True  # en pausa no consume puntos de la simulación
        try:
            lat, lon, speed, accuracy = next(self._sim_iter)
        except StopIteration:
            return False
        self._feed({"lat": lat, "lon": lon, "speed_mps": speed,
                    "accuracy_m": accuracy})
        return True

    def _feed(self, point):
        result = self.tracker.on_location(
            point["lat"], point["lon"], time.time(),
            speed_mps=point.get("speed_mps"),
            accuracy_m=point.get("accuracy_m"))
        if result == "ignorado_precision":
            self.lbl_msg.text = "Precisión insuficiente (> 20 m): lectura ignorada."
        elif result == "ignorado_salto":
            self.lbl_msg.text = "Salto de GPS detectado (> 12 m/s): lectura ignorada."
        self._refresh()

    # ------------------------------------------------------------ servicio (Android)
    def _begin_service(self):
        now = time.time()
        self._session_id = str(time.time_ns())
        self._simulated = False
        # 1) Comando primero: cuando el servicio arranque, ya está en disco.
        write_command(self._data_dir(), "start", self._session_id)
        self._set_keep_screen_on(True)
        # 2) Lanzar el servicio en primer plano (clase generada por p4a:
        #    <paquete>.ServiceGps.start(ctx, icono, titulo, texto, argumento)).
        try:
            from jnius import autoclass
            activity = autoclass('org.kivy.android.PythonActivity').mActivity
            service_cls = autoclass('com.futboltrain.futboltrain.ServiceGps')
            service_cls.start(activity, "", "FutbolTrain",
                              "Registrando recorrido GPS…", self._data_dir())
        except Exception:
            self._set_keep_screen_on(False)
            self.lbl_msg.text = "No se pudo iniciar el servicio GPS en segundo plano."
            self._refresh()
            return
        self._service_active = True
        self.lbl_state.text = "Iniciando servicio…"
        self.lbl_signal.text = "Buscando señal GPS…"
        self.lbl_msg.text = ("Grabando en segundo plano: podés apagar la "
                             "pantalla y seguir entrenando.")
        self._refresh_buttons("recording")
        self._poll_snapshot()

    def _service_command(self, action):
        write_command(self._data_dir(), action, self._session_id)

    def _poll_snapshot(self, dt=None):
        if not is_android():
            return
        snap = read_snapshot(self._data_dir())
        if not snap:
            return
        state = snap.get("state")
        updated = float(snap.get("updated_at", 0) or 0)
        if (state in ("recording", "paused") and updated
                and time.time() - updated > STALE_SNAPSHOT_S):
            snap = self._recover_stale(snap)
        self._service_active = snap.get("state") in ("recording", "paused")
        self._refresh_from_snapshot(snap)

    def _recover_stale(self, snap):
        """
        El servicio murió a mitad de sesión: se rescata lo último
        publicado en gps_live.json una sola vez (dedupe por session_id
        en ProgressStore.add_gps_session) y se marca interrumpido.
        """
        now = time.time()
        dist = float(snap.get("distance_m", 0) or 0)
        elapsed = float(snap.get("elapsed_s", 0) or 0)
        seg_start = snap.get("segment_start")
        if snap.get("state") == "recording" and seg_start:
            elapsed = float(snap.get("accum_s", 0) or 0) + max(now - float(seg_start), 0.0)
        xp, titulos = (0, [])
        if dist > 0:
            xp, titulos = app().store.add_gps_session(
                dist, elapsed, session_id=snap.get("session_id") or None,
                max_speed_mps=float(snap.get("max_speed_mps", 0) or 0),
                route=snap.get("route") or [], source="gps",
                finished_at=now)
        recovered = dict(snap)
        recovered.update({
            "state": "finished",
            "interrupted": True,
            "updated_at": now,
            "elapsed_s": elapsed,
            "xp_awarded": xp,
            "achievement_titles": titulos,
        })
        write_snapshot(self._data_dir(), recovered)
        self.lbl_msg.text = "Sesión recuperada tras interrumpirse el servicio." + (
            " (+%d XP)" % xp if xp else "")
        return recovered

    def _refresh_from_snapshot(self, snap):
        now = time.time()
        state = snap.get("state", "stopped")
        elapsed = float(snap.get("elapsed_s", 0) or 0)
        if state == "recording" and snap.get("segment_start"):
            elapsed = float(snap.get("accum_s", 0) or 0) + max(
                now - float(snap["segment_start"]), 0.0)
        dist = float(snap.get("distance_m", 0) or 0)
        weight = self._weight()
        pace = ((elapsed / 60.0) / (dist / 1000.0)) if dist > 0 else None
        calories = weight * (dist / 1000.0) * 1.05

        self.lbl_state.text = ("Interrumpido" if snap.get("interrupted")
                               else _STATE_LABELS.get(state, state))
        acc = snap.get("last_accuracy_m")
        if snap.get("simulated"):
            signal = "Servicio en segundo plano (simulación)"
        elif acc is not None:
            acc = float(acc)
            if acc <= 10:
                signal = "Buena (±%.0f m)" % acc
            elif acc <= 20:
                signal = "Aceptable (±%.0f m)" % acc
            else:
                signal = "Débil (±%.0f m): se ignoran lecturas" % acc
        elif snap.get("status_text"):
            signal = str(snap["status_text"])
        elif state == "recording":
            signal = "Buscando señal GPS…"
        else:
            signal = "Sin señal todavía"
        self.lbl_signal.text = signal

        self.vals["distancia"].text = _fmt_distancia(dist)
        self.vals["tiempo"].text = _fmt_tiempo(elapsed)
        self.vals["vel_actual"].text = "%.1f km/h" % (
            float(snap.get("current_speed_mps", 0) or 0) * 3.6)
        self.vals["vel_max"].text = "%.1f km/h" % (
            float(snap.get("max_speed_mps", 0) or 0) * 3.6)
        self.vals["ritmo"].text = "%s min/km" % _fmt_ritmo(pace)
        self.vals["calorias"].text = "%.0f kcal" % calories
        self.route_canvas.set_route(snap.get("route", []))
        self.lbl_weight.text = "Peso del perfil: %s kg · Cámbialo en Perfil" % (
            _fmt_peso(weight))
        if state == "finished" and snap.get("xp_awarded"):
            msg = "Sesión finalizada · +%d XP" % int(snap["xp_awarded"])
            titulos = snap.get("achievement_titles") or []
            if titulos:
                msg += " · Logro: %s" % titulos[0]
            self.lbl_msg.text = msg
        self._refresh_buttons(state)

    # ------------------------------------------------------------ acciones
    def _on_pause(self, *a):
        if self._service_active:
            self._service_command("pause")
        elif self.tracker.state == "recording":
            self.tracker.pause(time.time())
            self._refresh()

    def _on_resume(self, *a):
        if self._service_active:
            self._service_command("resume")
            self.lbl_msg.text = ""
        elif self.tracker.state == "paused":
            self.tracker.resume(time.time())
            self.lbl_msg.text = ""
            self._refresh()

    def _on_finish(self, *a):
        if self._service_active:
            self._service_command("finish")
            self._set_keep_screen_on(False)
            self.lbl_msg.text = "Finalizando sesión GPS (servicio en segundo plano)…"
            self._poll_snapshot()
            return
        if self.tracker.state not in ("recording", "paused"):
            return
        now = time.time()
        snap = self.tracker.snapshot(now, self._weight())
        self.tracker.finish(now)
        if self._sim_event is not None:
            Clock.unschedule(self._sim_event)
            self._sim_event = None
        self._set_keep_screen_on(False)
        if snap["distance_m"] > 0:
            xp, titulos = app().store.add_gps_session(
                snap["distance_m"], snap["elapsed_s"],
                max_speed_mps=snap["max_speed_mps"], route=snap["route"],
                source="simulado_pc", finished_at=now)
            msg = "Sesión finalizada: %s en %s · +%d XP" % (
                _fmt_distancia(snap["distance_m"]),
                _fmt_tiempo(snap["elapsed_s"]), xp)
            if titulos:
                msg += " · Logro: %s" % titulos[0]
            self.lbl_msg.text = msg
        else:
            self.lbl_msg.text = "Sesión finalizada sin distancia registrada."
        self._refresh(now)

    # ------------------------------------------------------------ pantalla encendida
    def _set_keep_screen_on(self, on):
        """FLAG_KEEP_SCREEN_ON + WakeLock parcial (solo Android)."""
        if not is_android():
            return
        try:
            from jnius import autoclass
            activity = autoclass('org.kivy.android.PythonActivity').mActivity
            window = activity.getWindow()
            try:
                flag = autoclass(
                    r'android.view.WindowManager$LayoutParams').FLAG_KEEP_SCREEN_ON
            except Exception:
                flag = 128  # FLAG_KEEP_SCREEN_ON = 0x80
            if on:
                window.addFlags(flag)
            else:
                window.clearFlags(flag)
        except Exception:
            pass
        try:
            from jnius import autoclass
            activity = autoclass('org.kivy.android.PythonActivity').mActivity
            context = autoclass('android.content.Context')
            power_manager_cls = autoclass('android.os.PowerManager')
            pm = activity.getSystemService(context.POWER_SERVICE)
            if on and self._wakelock is None:
                self._wakelock = pm.newWakeLock(
                    power_manager_cls.PARTIAL_WAKE_LOCK,
                    'FutbolTrain:TrackerGPS')
                self._wakelock.acquire()
            elif not on and self._wakelock is not None:
                try:
                    if self._wakelock.isHeld():
                        self._wakelock.release()
                except Exception:
                    pass
                self._wakelock = None
        except Exception:
            pass

    def release_wake_lock(self):
        self._set_keep_screen_on(False)

    # ------------------------------------------------------------ UI (modo local PC)
    def _refresh_buttons(self, state=None):
        state = state or self.tracker.state
        allowed = {
            "stopped": {"start"},
            "finished": {"start"},
            "recording": {"pause", "finish"},
            "paused": {"resume", "finish"},
        }.get(state, set())
        for key, btn in self._btns.items():
            bg, fg = self._btn_styles[key]
            if key in allowed:
                btn.disabled = False
                btn.set_bg(bg)
                btn.color = rgba(fg)
            else:
                btn.disabled = True
                btn.set_bg("#e5e7eb")
                btn.color = rgba(MUTED)

    def _refresh(self, now=None):
        if self._service_active:
            return  # manda el snapshot del servicio
        now = time.time() if now is None else now
        snap = self.tracker.snapshot(now, self._weight())
        self.lbl_state.text = _STATE_LABELS.get(snap["state"], snap["state"])

        acc = snap["last_accuracy_m"]
        if self._simulated and snap["state"] in ("recording", "paused"):
            signal = "Simulación en PC (sin GPS real)"
        elif acc is not None:
            if acc <= 10:
                signal = "Buena (±%.0f m)" % acc
            elif acc <= 20:
                signal = "Aceptable (±%.0f m)" % acc
            else:
                signal = "Débil (±%.0f m): se ignoran lecturas" % acc
        elif self._provider_status_text:
            signal = self._provider_status_text
        elif snap["state"] == "recording":
            signal = "Buscando señal GPS…"
        else:
            signal = "Sin señal todavía"
        self.lbl_signal.text = signal

        self.vals["distancia"].text = _fmt_distancia(snap["distance_m"])
        self.vals["tiempo"].text = _fmt_tiempo(snap["elapsed_s"])
        self.vals["vel_actual"].text = "%.1f km/h" % (
            snap["current_speed_mps"] * 3.6)
        self.vals["vel_max"].text = "%.1f km/h" % (snap["max_speed_mps"] * 3.6)
        self.vals["ritmo"].text = "%s min/km" % _fmt_ritmo(
            snap["pace_min_per_km"])
        self.vals["calorias"].text = "%.0f kcal" % snap["calories_kcal"]
        self.route_canvas.set_route(snap["route"])
        self.lbl_weight.text = "Peso del perfil: %s kg · Cámbialo en Perfil" % (
            _fmt_peso(self._weight()))
        self._refresh_buttons()

    # ------------------------------------------------------------ ciclo de pantalla
    def on_enter(self, *a):
        if is_android():
            self._poll_snapshot()
            if self._poll_event is None:
                self._poll_event = Clock.schedule_interval(
                    lambda dt: self._poll_snapshot(), 1.0)
        else:
            self._refresh()

    def on_leave(self, *a):
        if self._poll_event is not None:
            Clock.unschedule(self._poll_event)
            self._poll_event = None
