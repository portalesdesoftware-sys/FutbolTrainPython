# -*- coding: utf-8 -*-
# Configuración de Buildozer para generar el APK de Android
# Documentación: https://buildozer.readthedocs.io

[app]
title = FutbolTrain
package.name = futboltrain
package.domain = com.futboltrain
source.dir = .
source.include_exts = py,png,jpg,kv,json,md
version = 1.0.0
requirements = python3,kivy==2.3.0
orientation = portrait
fullscreen = 0

# Android
android.permissions = INTERNET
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

[buildozer]
log_level = 2
warn_on_root = 1
