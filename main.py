# -*- coding: utf-8 -*-
"""
FutbolTrain - Entrenamientos de fútbol por posición (Python + Kivy 2.3.0).

Estructura:
    main.py            Solo el arranque de la app (y el cambio de tema).
    core/              Datos, lógica y progreso, sin Kivy.
    ui/widgets.py      Widgets y helpers visuales responsive (+ temas).
    ui/screens.py      Inicio, Posiciones, Entrenamiento, Detalle, Progreso, Perfil.
    ui/tracker_screen.py  Tracker GPS (Fases 2-3).
    ui/timer_screen.py    Temporizador de series/descanso (Fase 5).
    ui/splash_screen.py   Pantalla de carga inicial (Fase 5).
    service/gps_main.py   Servicio GPS en segundo plano (Fase 3).

El progreso se sigue guardando en progress.json dentro de user_data_dir
con el mismo esquema base, para no perder datos existentes.

Ejecutar en PC:  python main.py
Compilar APK:    buildozer android debug   (ver crear_apk_android.bat)
"""
import os

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.screenmanager import ScreenManager

from core.storage import ProgressStore
from ui.screens import (DetailScreen, HomeScreen, PositionsScreen,
                        ProfileScreen, ProgressScreen, TrainingScreen)
from ui.splash_screen import SplashScreen
from ui.timer_screen import TimerScreen
from ui.tracker_screen import TrackerScreen


class FutbolTrainApp(App):
    def _make_screen_manager(self, include_splash=True):
        sm = ScreenManager()
        if include_splash:
            sm.add_widget(SplashScreen(name="splash"))
        sm.add_widget(HomeScreen(name="home"))
        sm.add_widget(PositionsScreen(name="positions"))
        sm.add_widget(TrainingScreen(name="training"))
        sm.add_widget(DetailScreen(name="detail"))
        sm.add_widget(ProgressScreen(name="progress"))
        sm.add_widget(ProfileScreen(name="profile"))
        sm.add_widget(TrackerScreen(name="tracker"))
        sm.add_widget(TimerScreen(name="timer"))
        return sm

    def build(self):
        self.title = "FutbolTrain"
        # En Android user_data_dir es persistente; en PC queda junto al proyecto.
        folder = getattr(self, "user_data_dir", None) or \
            os.path.dirname(os.path.abspath(__file__))
        self.store = ProgressStore(os.path.join(folder, "progress.json"))

        # Modo oscuro: aplicar la paleta ANTES de construir las pantallas.
        from ui import widgets as _widgets
        _widgets.apply_theme(bool(self.store.data.get("dark_mode")))

        return self._make_screen_manager()

    def apply_theme_rebuild(self, dark):
        """
        Cambia claro/oscuro al instante: muta la paleta en los módulos
        ya importados y reemplaza las pantallas dentro del mismo
        ScreenManager (las nuevas se construyen con los colores nuevos
        y se vuelve a la pantalla anterior).
        """
        from ui import widgets as _widgets
        _widgets.apply_theme(bool(dark))

        sm = self.root
        previous = "profile"
        if sm is not None:
            try:
                previous = sm.current
            except Exception:
                previous = "profile"
            # Detener relojes de las pantallas viejas (tracker/temporizador).
            for scr_name, attrs in (("tracker", ("_poll_event", "_sim_event")),
                                    ("timer", ("_clock_event",))):
                try:
                    scr = sm.get_screen(scr_name)
                    for attr in attrs:
                        event = getattr(scr, attr, None)
                        if event is not None:
                            Clock.unschedule(event)
                except Exception:
                    pass
            for scr in list(sm.screens):
                sm.remove_widget(scr)

        new_screens = self._make_screen_manager(include_splash=False)
        for scr in list(new_screens.screens):
            new_screens.remove_widget(scr)
            sm.add_widget(scr)
        if previous and previous != "splash":
            try:
                sm.current = previous
            except Exception:
                sm.current = "home"

    def on_stop(self):
        # Si se cierra la app grabando, soltar los bloqueos de pantalla.
        for scr_name, method in (("tracker", "release_wake_lock"),
                                 ("timer", "_set_keep_screen_on")):
            try:
                scr = self.root.get_screen(scr_name)
                if method == "release_wake_lock":
                    scr.release_wake_lock()
                else:
                    scr._set_keep_screen_on(False)
            except Exception:
                pass


if __name__ == "__main__":
    FutbolTrainApp().run()
