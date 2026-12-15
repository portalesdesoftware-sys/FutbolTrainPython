# -*- coding: utf-8 -*-
"""
Temporizador de series y descanso (Fase 5).
La lógica vive en core.timer (testeable); esta pantalla solo la muestra:
anillo de progreso, steppers de Trabajo/Descanso/Series, beep y
vibración al cambiar de fase, y pantalla encendida mientras corre.
"""
import math
import os
import time

try:
    from kivy.core.audio import SoundLoader
except Exception:  # sin backend de audio: el temporizador sigue en silencio
    SoundLoader = None

from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import Screen

from core.gps_provider import is_android
from core.timer import TimerSession, parse_rest_seconds, parse_work_seconds
from ui.widgets import (ACCENT, MUTED, PRIMARY, PRIMARY_SOFT, SUCCESS,
                        SUCCESS_SOFT, WARNING_SOFT, DANGER_SOFT, TEXT,
                        RoundedButton, RoundedCard, TimerRing, header,
                        mk_label, rgba, screen_root, scroll_content,
                        section_title)


def _fmt_mmss(segundos):
    total = int(math.ceil(max(float(segundos or 0), 0.0)))
    return "%02d:%02d" % (total // 60, total % 60)


class TimerScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.session = TimerSession()
        self.return_to = "home"
        self._sound = self._load_sound()
        self._keep_on = False

        root = screen_root()
        root.add_widget(header(
            "Temporizador", "Series y descanso con aviso sonoro",
            on_back=lambda: setattr(self.manager, "current", self.return_to)))
        self.scroll, content = scroll_content()

        self.lbl_title = mk_label("Temporizador personalizado",
                                  size=18, bold=True, halign="center")
        content.add_widget(self.lbl_title)

        ring_row = BoxLayout(orientation="horizontal", size_hint_y=None,
                             height=dp(238))
        ring_row.add_widget(BoxLayout())
        self.ring = TimerRing()
        ring_row.add_widget(self.ring)
        ring_row.add_widget(BoxLayout())
        content.add_widget(ring_row)

        self.lbl_series = mk_label("", size=15, bold=True, color=PRIMARY,
                                   halign="center")
        content.add_widget(self.lbl_series)

        content.add_widget(section_title("Configuración"))
        settings = RoundedCard(orientation="vertical", spacing=dp(10),
                               padding=(dp(14), dp(12)), size_hint_y=None)
        self._step_vals = {}
        for key, caption in (("work", "TRABAJO"), ("rest", "DESCANSO"),
                             ("series", "SERIES")):
            settings.add_widget(self._stepper_row(key, caption))
        settings.bind(minimum_height=settings.setter("height"))
        content.add_widget(settings)

        self.btn_main = RoundedButton(
            bg=PRIMARY, radius=16, text="Iniciar", font_size=sp(17),
            size_hint_y=None, height=dp(56))
        self.btn_main.bind(on_press=lambda *a: self._on_main())
        content.add_widget(self.btn_main)

        action_row = BoxLayout(orientation="horizontal", spacing=dp(10),
                               size_hint_y=None, height=dp(50))
        self.btn_skip = RoundedButton(
            bg=PRIMARY_SOFT, radius=14, text_color=PRIMARY, text="Saltar fase",
            font_size=sp(15), size_hint=(1, None), height=dp(50))
        self.btn_skip.bind(on_press=lambda *a: self._on_skip())
        self.btn_reset = RoundedButton(
            bg=DANGER_SOFT, radius=14, text_color="#dc2626", text="Reiniciar",
            font_size=sp(15), size_hint=(1, None), height=dp(50))
        self.btn_reset.bind(on_press=lambda *a: self._on_reset())
        action_row.add_widget(self.btn_skip)
        action_row.add_widget(self.btn_reset)
        content.add_widget(action_row)

        content.add_widget(mk_label(
            "Suena un beep y vibra al terminar cada fase. La pantalla "
            "se mantiene encendida mientras el temporizador corre.",
            size=12, color=MUTED, halign="center"))

        root.add_widget(self.scroll)
        self.add_widget(root)

        # El reloj vive siempre, pero solo actúa si esta pantalla es la actual.
        self._clock_event = Clock.schedule_interval(self._tick, 0.25)
        self._refresh()

    # ------------------------------------------------------------ construcción
    def _stepper_row(self, key, caption):
        row = BoxLayout(orientation="horizontal", spacing=dp(10),
                        size_hint_y=None, height=dp(46))
        row.add_widget(mk_label(caption, size=13, bold=True, color=MUTED))
        spacer = BoxLayout()
        row.add_widget(spacer)
        btn_minus = RoundedButton(bg=PRIMARY_SOFT, radius=12,
                                  text_color=PRIMARY, text="−",
                                  font_size=sp(20), size_hint=(None, None),
                                  size=(dp(46), dp(46)))
        btn_minus.bind(on_press=lambda *a, k=key: self._adjust(k, -1))
        val = mk_label("-", size=17, bold=True, halign="center")
        val.size_hint = (None, None)
        val.width = dp(86)
        btn_plus = RoundedButton(bg=PRIMARY_SOFT, radius=12,
                                 text_color=PRIMARY, text="+",
                                 font_size=sp(20), size_hint=(None, None),
                                 size=(dp(46), dp(46)))
        btn_plus.bind(on_press=lambda *a, k=key: self._adjust(k, 1))
        row.add_widget(btn_minus)
        row.add_widget(val)
        row.add_widget(btn_plus)
        self._step_vals[key] = val
        self._step_btns = getattr(self, "_step_btns", [])
        self._step_btns.extend([btn_minus, btn_plus])
        return row

    def _load_sound(self):
        if SoundLoader is None:
            return None
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for cand in (os.path.join(root, "assets", "beep.wav"),
                     os.path.join("assets", "beep.wav")):
            if os.path.exists(cand):
                try:
                    snd = SoundLoader.load(cand)
                except Exception:
                    snd = None
                if snd is not None:
                    return snd
        return None

    # ------------------------------------------------------------ configuración
    def configure(self, exercise=None, title="", work_s=None, rest_s=None,
                  total_series=None):
        """Prepara una sesión nueva (desde un ejercicio o a mano)."""
        if exercise is not None:
            title = title or exercise.get("name", "Temporizador")
            if work_s is None:
                work_s = parse_work_seconds(exercise.get("reps", ""))
            if rest_s is None:
                rest_s = parse_rest_seconds(exercise.get("rest", ""))
            if total_series is None:
                try:
                    total_series = int(exercise.get("series", 4))
                except (TypeError, ValueError):
                    total_series = 4
        self.session.configure(
            work_s if work_s is not None else 40.0,
            rest_s if rest_s is not None else 60.0,
            total_series if total_series is not None else 4)
        self.lbl_title.text = title or "Temporizador personalizado"
        self._set_keep_screen_on(False)
        self._refresh()

    def _adjust(self, key, delta):
        if self.session.state in ("running", "paused"):
            return
        s = self.session
        if key == "work":
            s.configure(_clamp(s.work_s + delta * 10, 10, 600),
                        s.rest_s, s.total_series)
        elif key == "rest":
            s.configure(s.work_s, _clamp(s.rest_s + delta * 10, 5, 600),
                        s.total_series)
        elif key == "series":
            s.configure(s.work_s, s.rest_s,
                        max(1, min(s.total_series + delta, 20)))
        self._refresh()

    # ------------------------------------------------------------ sonido / vibración
    def _beep(self):
        if self._sound is None:
            return
        try:
            self._sound.stop()
            self._sound.play()
        except Exception:
            pass

    @staticmethod
    def _vibrate(segundos):
        if not is_android():
            return  # plyer no tiene vibrador en desktop (y su fallback loguea)
        try:
            from plyer import vibrator
            if vibrator.exists():
                vibrator.vibrate(time=segundos)
        except Exception:
            pass

    def _set_keep_screen_on(self, on):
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

    # ------------------------------------------------------------ acciones
    def _on_main(self, *a):
        now = time.time()
        state = self.session.state
        if state == "idle" or state == "finished":
            if state == "finished":
                self.session.configure(self.session.work_s, self.session.rest_s,
                                       self.session.total_series)
            self.session.start(now)
            self._set_keep_screen_on(True)
        elif state == "running":
            self.session.pause(now)
            self._set_keep_screen_on(False)
        elif state == "paused":
            self.session.resume(now)
            self._set_keep_screen_on(True)
        self._refresh(now)

    def _on_skip(self, *a):
        now = time.time()
        event = self.session.skip(now)
        if event:
            self._beep()
            self._vibrate(0.3)
        if self.session.state == "finished":
            self._set_keep_screen_on(False)
            self._finish_alert()
        self._refresh(now)

    def _on_reset(self, *a):
        self.session.configure(self.session.work_s, self.session.rest_s,
                               self.session.total_series)
        self._set_keep_screen_on(False)
        self._refresh()

    def _finish_alert(self):
        self._beep()
        self._vibrate(0.8)
        Clock.schedule_once(lambda dt: self._beep(), 0.35)

    # ------------------------------------------------------------ tick / UI
    def _tick(self, dt):
        # Sin guarda de pantalla actual a propósito: el temporizador debe
        # seguir y sonar aunque el usuario esté en otra pantalla (app abierta).
        if self.manager is None:
            return
        now = time.time()
        events = self.session.tick(now)
        for event in events:
            if event == "finished":
                self._set_keep_screen_on(False)
                self._finish_alert()
            else:
                self._beep()
                self._vibrate(0.3)
        self._refresh(now)

    def _refresh(self, now=None):
        now = time.time() if now is None else now
        snap = self.session.snapshot(now)
        state = snap["state"]
        phase = snap["phase"]

        if state == "finished":
            phase_text, color = "¡TERMINADO!", SUCCESS
        elif phase == "work":
            phase_text, color = "TRABAJO", PRIMARY
        elif phase == "rest":
            phase_text, color = "DESCANSO", ACCENT
        else:
            phase_text, color = "LISTO", MUTED
        if state == "paused":
            phase_text += " · PAUSA"
        self.ring.set_value(snap["progress"], _fmt_mmss(snap["remaining_s"]),
                            phase_text, color_hex=color if state != "idle" else MUTED)
        self.lbl_series.text = "Serie %d de %d" % (snap["series"],
                                                   snap["total_series"])

        self._step_vals["work"].text = _fmt_mmss(self.session.work_s)
        self._step_vals["rest"].text = _fmt_mmss(self.session.rest_s)
        self._step_vals["series"].text = str(self.session.total_series)
        editable = state in ("idle", "finished")
        for btn in getattr(self, "_step_btns", []):
            btn.disabled = not editable

        if state == "running":
            self.btn_main.text = "Pausar"
            self.btn_main.set_bg(WARNING_SOFT)
            self.btn_main.color = rgba(WARNING)
        elif state == "paused":
            self.btn_main.text = "Continuar"
            self.btn_main.set_bg(SUCCESS_SOFT)
            self.btn_main.color = rgba(SUCCESS)
        elif state == "finished":
            self.btn_main.text = "Iniciar de nuevo"
            self.btn_main.set_bg(PRIMARY)
            self.btn_main.color = rgba("#ffffff")
        else:
            self.btn_main.text = "Iniciar"
            self.btn_main.set_bg(PRIMARY)
            self.btn_main.color = rgba("#ffffff")

        can_skip = state in ("running", "paused")
        self.btn_skip.disabled = not can_skip
        self.btn_reset.disabled = state == "idle"


def _clamp(valor, minimo, maximo):
    return max(float(minimo), min(float(valor), float(maximo)))
