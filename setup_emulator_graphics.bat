@echo off
REM Emulator Graphics Optimization Script
REM Fixes Vulkan rendering warnings

echo Configuring emulator graphics settings...

REM Find emulator path
set EMULATOR_PATH=
if exist "%USERPROFILE%\AppData\Local\Android\Sdk\emulator\emulator.exe" (
    set EMULATOR_PATH=%USERPROFILE%\AppData\Local\Android\Sdk\emulator\emulator.exe
) else if exist "D:\Android\Sdk\emulator\emulator.exe" (
    set EMULATOR_PATH=D:\Android\Sdk\emulator\emulator.exe
) else if exist "E:\Android\Sdk\emulator\emulator.exe" (
    set EMULATOR_PATH=E:\Android\Sdk\emulator\emulator.exe
) else if exist "E:\Tool\Android\AndroidSDK\emulator\emulator.exe" (
    set EMULATOR_PATH=E:\Tool\Android\AndroidSDK\emulator\emulator.exe
)

if "%EMULATOR_PATH%"=="" (
    echo Emulator path not found. Please set EMULATOR_PATH environment variable manually.
    pause
    exit /b 1
)

echo Found emulator path: %EMULATOR_PATH%

REM Set emulator name
set EMULATOR_NAME=AndroidWorldAvd

REM Start emulator with graphics optimizations
echo Starting emulator with graphics optimizations...
"%EMULATOR_PATH%" -avd %EMULATOR_NAME% -no-snapshot -grpc 8554 ^
    -gpu guest ^
    -memory 2048 ^
    -no-accel ^
    -skin 1080x1920 ^
    -feature -Vulkan ^
    -prop ro.opengles.version=196608

echo Emulator started successfully with graphics optimizations applied.
pause