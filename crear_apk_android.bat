@echo off
setlocal EnableExtensions EnableDelayedExpansion
title FutbolTrain - APK automatico desde GitHub Actions
cd /d "%~dp0"

if not defined GITHUB_REPO set "GITHUB_REPO=FutbolTrainPython"
set "WORKFLOW=android.yml"
set "ARTIFACT=futboltrain-apk"
set "PATH=%PATH%;C:\Program Files\GitHub CLI;C:\Program Files\Git\bin;C:\Program Files\Git\cmd"

echo ==================================================
echo  FutbolTrain - APK AUTOMATICO desde GitHub
echo  Carpeta: %CD%
echo  Repo:    %GITHUB_REPO%
echo ==================================================
echo.
echo Modo automatico: instala herramientas si faltan,
echo sube el codigo, ejecuta el workflow en GitHub,
echo espera la compilacion y descarga el APK.
echo.

if not exist "main.py" goto carpeta_mal
if not exist "buildozer.spec" goto carpeta_mal
if not exist ".github\workflows\%WORKFLOW%" goto carpeta_mal
goto paso_gh

:carpeta_mal
echo ERROR: faltan main.py / buildozer.spec / .github\workflows\%WORKFLOW%
echo Ejecuta este .bat desde la carpeta FutbolTrainPython.
pause
exit /b 1

:: ---------------- 1) GitHub CLI (automatico) ----------------
:paso_gh
where gh >nul 2>&1
if not errorlevel 1 goto login_gh
echo [auto] GitHub CLI no encontrado, instalando con winget...
winget install --id GitHub.cli -e --source winget --silent --accept-package-agreements --accept-source-agreements >nul
where gh >nul 2>&1
if not errorlevel 1 goto login_gh
echo [auto] gh sigue sin estar en el PATH, revisando rutas conocidas.
if exist "C:\Program Files\GitHub CLI\gh.exe" goto login_gh
goto manual

:login_gh
:: Login 100% automatico si defines GH_TOKEN o GITHUB_TOKEN en el sistema
if defined GH_TOKEN goto token_gh
if defined GITHUB_TOKEN goto token_github
goto sesion_check

:token_gh
echo [auto] Iniciando sesion con GH_TOKEN...
echo %GH_TOKEN% | gh auth login --with-token >nul 2>&1
goto sesion_check

:token_github
echo [auto] Iniciando sesion con GITHUB_TOKEN...
echo %GITHUB_TOKEN% | gh auth login --with-token >nul 2>&1
goto sesion_check

:sesion_check
gh auth status >nul 2>&1
if not errorlevel 1 goto usuario_gh
echo [auto] Sin sesion: abriendo el navegador para autorizar en GitHub.
echo [auto] Es el UNICO paso manual si no usas token ^(autorizar en el navegador^).
gh auth login --hostname github.com --git-protocol https --web
gh auth status >nul 2>&1
if errorlevel 1 goto manual

:usuario_gh
for /f "delims=" %%i in ('gh api user --jq .login 2^>nul') do set "GH_USER=%%i"
if not defined GH_USER goto manual
gh auth setup-git >nul 2>&1
echo [auto] Usuario GitHub: %GH_USER%
echo [auto] Repo destino:   %GH_USER%/%GITHUB_REPO%
echo.

:: ---------------- 2) Git (automatico) ----------------
where git >nul 2>&1
if not errorlevel 1 goto git_lista
echo [auto] Git no encontrado, instalando con winget...
winget install --id Git.Git -e --source winget --silent --accept-package-agreements --accept-source-agreements >nul
where git >nul 2>&1
if not errorlevel 1 goto git_lista
if exist "C:\Program Files\Git\bin\git.exe" goto git_lista
goto manual

:git_lista
git config user.name "%GH_USER%"
git config user.email "%GH_USER%@users.noreply.github.com"
if exist ".git" goto remoto_existe
git init -b main >nul
echo [auto] Repo Git local creado.

:remoto_existe
git remote get-url origin >nul 2>&1
if not errorlevel 1 goto subir_codigo
gh repo view "%GH_USER%/%GITHUB_REPO%" >nul 2>&1
if errorlevel 1 goto crear_repo
echo [auto] El repo ya existe en GitHub, agregando remoto origin...
git remote add origin "https://github.com/%GH_USER%/%GITHUB_REPO%.git"
goto subir_codigo

:crear_repo
echo.
echo [auto] Creando repo %GH_USER%/%GITHUB_REPO% y subiendo el codigo...
git add -A
set "HAY_CAMBIOS="
for /f "delims=" %%i in ('git status --porcelain 2^>nul') do set "HAY_CAMBIOS=1"
if defined HAY_CAMBIOS git commit -m "FutbolTrain Python - APK via GitHub Actions" >nul
gh repo create "%GITHUB_REPO%" --public --description "FutbolTrain entrenamientos futbol Python Kivy APK Android" --source=. --remote=origin --push
if errorlevel 1 goto error_repo
set "CREADO=1"
echo [auto] Repo creado. El push ya disparo el workflow automaticamente.
goto esperar_run

:: ---------------- 3) Subir cambios y lanzar workflow ----------------
:subir_codigo
echo.
echo [auto] Subiendo codigo a GitHub...
set "OLD_RUN_ID="
for /f "delims=" %%i in ('gh run list --repo %GH_USER%/%GITHUB_REPO% --workflow %WORKFLOW% --limit 1 --json databaseId --jq .[0].databaseId 2^>nul') do set "OLD_RUN_ID=%%i"
git add -A
set "HAY_CAMBIOS="
for /f "delims=" %%i in ('git status --porcelain 2^>nul') do set "HAY_CAMBIOS=1"
if defined HAY_CAMBIOS git commit -m "FutbolTrain Python - actualizacion para APK" >nul
git branch -M main
git push -u origin main
if errorlevel 1 goto error_push
if defined HAY_CAMBIOS echo [auto] Push enviado: el workflow ya se disparo solo, no se lanza dos veces.
if defined HAY_CAMBIOS goto esperar_run

echo.
echo [auto] Sin cambios nuevos: lanzando workflow %WORKFLOW% en GitHub Actions...
gh workflow run %WORKFLOW% --repo "%GH_USER%/%GITHUB_REPO%" --ref main
if errorlevel 1 goto error_dispatch
timeout /t 8 /nobreak >nul

:: ---------------- 4) Esperar la compilacion ----------------
:esperar_run
set "INTENTOS=0"
:buscar_run
set "RUN_ID="
for /f "delims=" %%i in ('gh run list --repo %GH_USER%/%GITHUB_REPO% --workflow %WORKFLOW% --limit 1 --json databaseId --jq .[0].databaseId 2^>nul') do set "RUN_ID=%%i"
if not defined RUN_ID goto sin_run_nuevo
if "%RUN_ID%"=="%OLD_RUN_ID%" goto sin_run_nuevo
goto run_encontrado

:sin_run_nuevo
set /a INTENTOS+=1
if "%INTENTOS%"=="1" echo [auto] Esperando que GitHub registre el run nuevo ^(el ultimo visible puede ser uno anterior^)...
if %INTENTOS% LSS 18 goto reintentar_buscar
echo ERROR: GitHub no registro un run nuevo del workflow.
echo Revisa: https://github.com/%GH_USER%/%GITHUB_REPO%/actions
pause
exit /b 1

:reintentar_buscar
timeout /t 10 /nobreak >nul
goto buscar_run

:run_encontrado
echo.
echo [auto] Run: https://github.com/%GH_USER%/%GITHUB_REPO%/actions/runs/%RUN_ID%
echo [auto] Compilando APK en GitHub ^(10-20 min^). No cierres esta ventana.
gh run watch %RUN_ID% --repo "%GH_USER%/%GITHUB_REPO%" --exit-status
if not errorlevel 1 goto descargar_apk
echo.
echo ==================================================
echo  LA COMPILACION FALLO EN GITHUB. Ultimas lineas del error:
echo ==================================================
gh run view %RUN_ID% --repo "%GH_USER%/%GITHUB_REPO%" --log-failed
echo.
echo Detalle completo: https://github.com/%GH_USER%/%GITHUB_REPO%/actions/runs/%RUN_ID%
pause
exit /b 1

:: ---------------- 5) Descargar el APK ----------------
:descargar_apk
echo.
echo [auto] Compilacion terminada. Descargando artefacto "%ARTIFACT%"...
if not exist "APK_salida" mkdir "APK_salida"
del /q "APK_salida\*.*" >nul 2>&1
gh run download %RUN_ID% --repo "%GH_USER%/%GITHUB_REPO%" -n %ARTIFACT% -D APK_salida
if errorlevel 1 goto error_descarga
set "APKFILE="
for %%f in ("APK_salida\*.apk") do set "APKFILE=%%f"
if not defined APKFILE goto error_descarga
copy /y "%APKFILE%" "FutbolTrain.apk" >nul
echo.
echo ==================================================
echo  APK LISTO: %CD%\FutbolTrain.apk
echo  Origen   : %APKFILE%
echo  Pasalo a tu celular e instalalo ^(activar Instalar
echo  aplicaciones desconocidas en Ajustes - Seguridad^).
echo ==================================================
start "" explorer.exe "%CD%"
pause
exit /b 0

:: ---------------- Errores y modo manual ----------------
:error_repo
echo ERROR: gh no pudo crear el repo. Revisa tu sesion con: gh auth status
pause
exit /b 1

:error_push
echo ERROR: git push fallo. Revisa en https://github.com/%GH_USER%/%GITHUB_REPO%
pause
exit /b 1

:error_dispatch
echo ERROR: no se pudo ejecutar el workflow.
echo Puede que el archivo .github/workflows/%WORKFLOW% aun no este en la rama main.
echo Sube el codigo primero y vuelve a ejecutar este .bat.
pause
exit /b 1

:error_descarga
echo ERROR: el run termino pero no se pudo descargar el APK.
echo Descargalo manualmente desde:
echo https://github.com/%GH_USER%/%GITHUB_REPO%/actions/runs/%RUN_ID%
pause
exit /b 1

:manual
echo ==================================================
echo  MODO MANUAL ^(winget/gh/git no disponibles^)
echo ==================================================
echo  1. Instala GitHub CLI y Git: https://cli.github.com y https://git-scm.com
echo  2. O crea el repo en https://github.com/new ^(nombre "%GITHUB_REPO%"^),
echo     sube TODOS los archivos ^(incluida .github^) por la web.
echo  3. Actions -^> Build Android APK -^> Run workflow.
echo  4. Al terminar: Artifacts -^> %ARTIFACT% -^> descargar el .apk.
if defined GH_USER echo Tu Actions: https://github.com/%GH_USER%/%GITHUB_REPO%/actions
start "" "https://github.com/new"
pause
exit /b 1
