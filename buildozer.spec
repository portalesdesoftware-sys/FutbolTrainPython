# -*- coding: utf-8 -*-
# Configuración de Buildozer para generar el APK de Android
# Documentación: https://buildozer.readthedocs.io

[app]
title = FutbolTrain
package.name = futboltrain
package.domain = com.futboltrain
source.dir = .
source.include_exts = py,png,jpg,kv,json,md,wav
version = 1.0.0
# plyer==2.1.0: GPS (verificado en su fuente: gps.configure/start/stop).
# android: receta de p4a que trae android.permissions (permisos en runtime);
# kivy/pyjnius no la incluyen en sus dependencias, por eso va explícita.
requirements = python3,kivy==2.3.0,plyer==2.1.0,android
orientation = portrait
fullscreen = 0

# Android
# Fase 2: ubicación (runtime + manifest) y WakeLock (pantalla encendida).
# Fase 3: servicio en primer plano (gps) + notificación.
android.permissions = INTERNET,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION,WAKE_LOCK,FOREGROUND_SERVICE,FOREGROUND_SERVICE_LOCATION,POST_NOTIFICATIONS,VIBRATE
android.api = 33
android.minapi = 21
android.ndk = 25b
# android.archs (no android.arch): verificado en buildozer 1.5.0
# (targets/android.py:72-81 pide migrar de android.arch a android.archs).
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
# Clave verificada en buildozer 1.5.0 (targets/android.py:644): sin esto
# Buildozer clona p4a "master" (2026: Python 3.14 + autotools nuevos que
# rompen la receta libffi con LT_SYS_SYMBOL_USCORE). v2024.01.21 es el
# ultimo release de p4a y es coherente con kivy==2.3.0, NDK 25b y API 33.
p4a.branch = v2024.01.21
# Servicio en primer plano (Fase 3): formato verificado en p4a
# (bootstraps/common/build/build.py:466-490 y Service.tmpl.java):
# services = nombre:entrypoint:[foreground]
# Genera la clase Java com.futboltrain.futboltrain.ServiceGps en el
# proceso :service_gps, con notificación foreground automática.
services = gps:service/gps_main.py:foreground
# Icono y presplash (claves verificadas en buildozer 1.5.0,
# default.spec:46-94 y targets/android.py:1138-1148).
icon.filename = assets/icon.png
icon.adaptive_foreground.filename = assets/icon_fg.png
icon.adaptive_background.filename = assets/icon_bg.png
presplash.filename = assets/presplash.png
android.presplash_color = #1e3a8a

[buildozer]
log_level = 2
warn_on_root = 1
