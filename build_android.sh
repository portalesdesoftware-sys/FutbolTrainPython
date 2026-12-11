#!/usr/bin/env bash
# Script Linux/WSL que compila el APK con Buildozer.
# Lo llama crear_apk_android.bat - no hace falta ejecutarlo a mano.
set -e
set -o pipefail

cd "$(dirname "$0")"
export DEBIAN_FRONTEND=noninteractive

echo "=================================================="
echo " FutbolTrain - compilando APK Android (Buildozer)"
echo " Carpeta: $(pwd)"
echo "=================================================="

echo "[1/4] Instalando dependencias del sistema (puede pedir tu clave sudo)..."
sudo apt-get update
sudo apt-get install -y \
    python3 python3-pip python3-venv build-essential git \
    libsdl2-dev libsdl2-image-dev libsdl2-mixer-dev libsdl2-ttf-dev \
    libportmidi-dev libswscale-dev libavformat-dev libavcodec-dev \
    ffmpeg zlib1g-dev libffi-dev libssl-dev ccache \
    libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev \
    libmtdev1g-dev unzip wget curl

echo "[2/4] Preparando entorno Python para Buildozer..."
if [ ! -d ".venv-buildozer" ]; then
    python3 -m venv .venv-buildozer
fi
# shellcheck disable=SC1091
source .venv-buildozer/bin/activate
python -m pip install --upgrade pip
python -m pip install "buildozer==1.5.0" "cython==0.29.37" "virtualenv"

echo "[3/4] Compilando APK (primera vez descarga SDK/NDK, tarda varios minutos)..."
buildozer android debug

echo "[4/4] Copiando APK resultante..."
APK=$(ls -t bin/*.apk 2>/dev/null | head -n 1 || true)
if [ -z "$APK" ]; then
    echo "ERROR: Buildozer termino pero no se encontro bin/*.apk"
    exit 1
fi
cp -f "$APK" "./FutbolTrain.apk"
echo ""
echo "=================================================="
echo " APK LISTO: $(pwd)/FutbolTrain.apk"
echo " Origen : $APK"
echo " Pasa ese archivo a tu celular e instalalo."
echo "=================================================="
