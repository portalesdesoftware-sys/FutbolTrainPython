# -*- coding: utf-8 -*-
"""
FutbolTrain - Entrenamientos de fútbol por posición (Python + Kivy 2.3.0).

Estructura (Fase 1):
    main.py          Solo el arranque de la app.
    core/            Datos (trainings) y lógica/progreso (storage), sin Kivy.
    ui/widgets.py    Widgets y helpers visuales responsive.
    ui/screens.py    Las 6 pantallas.

El progreso se sigue guardando en progress.json dentro de user_data_dir
con el mismo esquema de siempre, para no perder datos existentes.

Ejecutar en PC:  python main.py
Compilar APK:    buildozer android debug   (ver crear_apk_android.bat)
"""
import os

from kivy.app import App
from kivy.uix.screenmanager import ScreenManager

from core.storage import ProgressStore
from ui.screens import (DetailScreen, HomeScreen, PositionsScreen,
                        ProfileScreen, ProgressScreen, TrainingScreen)
from ui.tracker_screen import TrackerScreen


class FutbolTrainApp(App):
    def build(self):
        self.title = "FutbolTrain"
        # En Android user_data_dir es persistente; en PC queda junto al proyecto.
        folder = getattr(self, "user_data_dir", None) or \
            os.path.dirname(os.path.abspath(__file__))
        self.store = ProgressStore(os.path.join(folder, "progress.json"))

        sm = ScreenManager()
        sm.add_widget(HomeScreen(name="home"))
        sm.add_widget(PositionsScreen(name="positions"))
        sm.add_widget(TrainingScreen(name="training"))
        sm.add_widget(DetailScreen(name="detail"))
        sm.add_widget(ProgressScreen(name="progress"))
        sm.add_widget(ProfileScreen(name="profile"))
        sm.add_widget(TrackerScreen(name="tracker"))
        return sm

    def on_stop(self):
        # Si se cierra la app grabando, soltar el WakeLock del tracker.
        try:
            self.root.get_screen("tracker").release_wake_lock()
        except Exception:
            pass


if __name__ == "__main__":
    FutbolTrainApp().run()
