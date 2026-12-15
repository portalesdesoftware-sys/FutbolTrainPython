# -*- coding: utf-8 -*-
"""
Pantalla de carga (Fase 5): marca FutbolTrain + barra de progreso
corta mientras la app termina de arrancar; luego pasa a Inicio.
(Distinta del presplash de Android, que se declara en buildozer.spec
con assets/presplash.png y se ve antes de que Kivy arranque.)
"""
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import Screen
from kivy.uix.widget import Widget

from ui.widgets import (ACCENT, MUTED, Avatar, FancyProgressBar, mk_label,
                        screen_root)


class SplashScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        root = screen_root()
        root.add_widget(Widget())  # spacer superior (centra el contenido)

        center = BoxLayout(orientation="vertical", spacing=dp(14),
                           padding=(dp(24), dp(10)), size_hint=(1, None))
        center.bind(minimum_height=center.setter("height"))

        avatar_row = BoxLayout(orientation="horizontal", size_hint_y=None,
                               height=dp(124))
        avatar_row.add_widget(BoxLayout())
        self.avatar = Avatar(size=(dp(124), dp(124)))
        self.avatar.set_letter("F")
        avatar_row.add_widget(self.avatar)
        avatar_row.add_widget(BoxLayout())
        center.add_widget(avatar_row)

        center.add_widget(mk_label("FutbolTrain", size=32, bold=True,
                                   halign="center"))
        center.add_widget(mk_label("Entrenamientos por posición",
                                   size=15, color=MUTED, halign="center"))

        bar_row = BoxLayout(orientation="horizontal", size_hint_y=None,
                            height=dp(14))
        bar_row.add_widget(BoxLayout())
        self.bar = FancyProgressBar(color_hex=ACCENT, height=dp(10))
        self.bar.size_hint = (None, None)
        self.bar.width = dp(220)
        bar_row.add_widget(self.bar)
        bar_row.add_widget(BoxLayout())
        center.add_widget(bar_row)

        center.add_widget(mk_label("Cargando tu progreso…", size=13,
                                   halign="center"))
        root.add_widget(center)
        root.add_widget(Widget())  # spacer inferior
        self.add_widget(root)

        self._progress = 0.0
        self._event = None

    def on_enter(self, *a):
        self._progress = 0.0
        self.bar.set_value(0, 100)
        if self._event is not None:
            Clock.unschedule(self._event)
        self._event = Clock.schedule_interval(self._tick, 0.05)

    def _tick(self, dt):
        # Si ya navegaron a otra pantalla, no robar el foco de vuelta a Inicio.
        if self.manager is None or self.manager.current_screen is not self:
            Clock.unschedule(self._event)
            self._event = None
            return False
        self._progress = min(self._progress + 0.09, 1.0)
        self.bar.set_value(int(self._progress * 100), 100)
        if self._progress >= 1.0:
            Clock.unschedule(self._event)
            self._event = None
            if self.manager is not None:
                self.manager.current = "home"
            return False
        return True
