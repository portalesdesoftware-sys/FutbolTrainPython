# FutbolTrain - Python (Kivy) para Android

Migración de la app React Native a **Python + Kivy**, lista para compilar a **APK de Android** con **Buildozer**.

Mismo contenido que la versión anterior:
- 4 posiciones: Portero, Defensa, Centrocampista, Delantero
- Bloques Train Effective: Calentamiento → Técnica → Táctica → Físico → Enfriamiento
- Progreso guardado localmente (JSON persistente en Android)

## Archivos

```
FutbolTrainPython/
├── main.py                  # Solo arranque de la app
├── core/
│   ├── trainings.py         # Datos de entrenamientos por posición
│   ├── storage.py           # Progreso local (progress.json, compatible)
│   ├── tracker.py           # Haversine, filtros GPS y métricas (puro, testeable)
│   ├── gps_provider.py      # plyer GPS en Android / ruta simulada en PC
│   └── progression.py       # XP, niveles, rangos, logros y misiones semanales
├── ui/
│   ├── widgets.py           # Widgets responsive y helpers visuales
│   ├── screens.py           # Inicio, Posiciones, Entrenamiento, Detalle, Progreso, Perfil
│   └── tracker_screen.py    # Pantalla Tracker GPS en vivo
├── tests/                   # Pruebas de tracker y progresión (unittest, sin Kivy)
├── buildozer.spec           # Configuración para generar el APK
├── requirements.txt         # kivy==2.3.0
└── .github/workflows/android.yml  # Compila el APK en la nube (GitHub)
```

## 1) Probar en PC (Windows)

```powershell
pip install kivy==2.3.0 plyer==2.1.0
python main.py
```

Se abre una ventana con la app. No necesitas Android Studio para esto.
(Usa Python 3.11/3.12: Kivy 2.3.0 no trae ruedas para versiones más nuevas.)

**Tracker GPS en PC:** abre *Tracker GPS* desde Inicio y pulsa Iniciar: se usa una **ruta simulada** (trote suave en circuito) para probar distancia, ritmo, calorías y la ruta en canvas sin GPS real.

**Tests (sin Kivy, solo lógica):**

```powershell
python -m unittest discover -s tests -v
```

**Fase 3 — segundo plano en Android:** al pulsar Iniciar en el celular se lanza `ServiceGps`, un servicio en primer plano (proceso `:service_gps`, notificación «Registrando recorrido GPS…») que sigue midiendo con la pantalla apagada. La actividad solo manda comandos por `gps_command.json` y lee `gps_live.json` (snapshot que publica el servicio); al finalizar, el servicio guarda la sesión **una sola vez** por `session_id`, y si el servicio muere a mitad de camino, al volver a la app la sesión se recupera desde el último snapshot. Permisos: ubicación precisa/aproximada (runtime), `POST_NOTIFICATIONS` (Android 13+, para ver la notificación en la bandeja; el servicio corre igual sin ella), `WAKE_LOCK` y `FOREGROUND_SERVICE`/`FOREGROUND_SERVICE_LOCATION` en el manifest.

**Fase 4 — historial y estadísticas:** cada sesión GPS guarda fecha, distancia, tiempo, velocidad media/máxima, ruta y origen (`gps`/`simulado_pc`) en `progress.json`. La pantalla Progreso muestra resumen de esta semana y este mes (con la comparación anterior), gráfico de barras de los últimos 7 días, récords (mejor distancia, mejor día, sesión más larga, velocidad máxima), historial de las últimas sesiones y la **meta semanal** en metros (editable en Perfil, default 10 km). Las sesiones anteriores a la Fase 4 se migran desde el log liviano sin duplicar.

**Fase 5 — acabado profesional:** temporizador de series/descanso (`core/timer.py` + pantalla con anillo, beep `assets/beep.wav` y vibración con `plyer.vibrator` al cambiar de fase; pantalla encendida mientras corre), **modo oscuro** conmutable al instante desde Perfil (persistente en `progress.json`), pantalla de carga propia al abrir la app y, a nivel Android, icono con variantes adaptativas + presplash (`buildozer.spec`: `icon.filename`, `icon.adaptive_foreground.filename`, `icon.adaptive_background.filename`, `presplash.filename`, `android.presplash_color`). Los logros ya se desbloquean de verdad desde la progresión (Fase 2).

## 2) Generar el APK con un doble clic: `crear_apk_android.bat` (GitHub Actions)

En la carpeta del proyecto haz doble clic en **`crear_apk_android.bat`**. No compila en tu PC: usa la nube de GitHub.

El `.bat`:

1. Instala **GitHub CLI (`gh`)** y **Git** automáticamente con `winget --silent` si faltan (sin preguntas), e inicia sesión: si defines la variable `GH_TOKEN` (o `GITHUB_TOKEN`) lo hace solo con `gh auth login --with-token`; si no, usa `gh auth login --web` con los valores por defecto ya dados (solo queda autorizar en el navegador la primera vez).
2. Crea el repo **`FutbolTrainPython`** en tu cuenta si no existe (`gh repo create --source=. --push`) o sube los cambios con `git push` si ya existe.
3. Ejecuta el workflow **`.github/workflows/android.yml`** (`gh workflow run`, o el propio `push` si el repo es nuevo).
4. Espera con `gh run watch` a que Buildozer compile el APK en los servidores de GitHub (10-20 min).
5. Descarga el artefacto `futboltrain-apk` (`gh run download`) y lo copia a **`FutbolTrain.apk`** en esta carpeta, abriendo el explorador.

> La variable `GITHUB_REPO` cambia el nombre del repo por defecto (`FutbolTrainPython`).
> Si GitHub CLI/Git no se pueden instalar, el `.bat` cae al modo manual: crear el repo en https://github.com/new, subir los archivos por la web, **Actions → Run workflow** y descargar el artefacto.

## 3) Generar el APK localmente (Linux o WSL2 Ubuntu)

```bash
sudo apt update
sudo apt install -y python3-pip build-essential git \
  libsdl2-dev libsdl2-image-dev libsdl2-mixer-dev libsdl2-ttf-dev \
  libportmidi-dev libswscale-dev libavformat-dev libavcodec-dev zlib1g-dev \
  libffi-dev libssl-dev ccache libgstreamer1.0-dev
pip3 install --user buildozer cython==0.29.37 virtualenv
buildozer android debug
```

El APK queda en `bin/`.

En Windows: instala **WSL2 + Ubuntu** y corre los comandos de arriba dentro de Ubuntu.

## 4) Instalar en el celular

1. Pasa el `.apk` al Android (USB, WhatsApp, Drive...).
2. Ajustes → Seguridad → **Instalar aplicaciones desconocidas** (permiso para tu navegador/gestor de archivos).
3. Abre el `.apk` e instala.

## Notas

- `buildozer.spec`: título `FutbolTrain`, paquete `com.futboltrain.futboltrain`, API 33, min API 21, arquitecturas arm64-v8a + armeabi-v7a.
- El APK de `debug` sirve para probar en tu celular. Para Play Store se necesita un build `release` firmado (Buildozer: `buildozer android release`).
