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
android.arch = arm64-v8a, armeabi-v7a
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
