@echo off
chcp 65001 > nul
setlocal EnableDelayedExpansion

REM Get script directory
set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

echo ============================================
echo Screen to GIF Launcher
echo ============================================
echo.

REM Priority 1: Use WorkBuddy managed Python (verified working)
set "WB_PYTHON=%USERPROFILE%\.workbuddy\binaries\python\versions\3.13.12\python.exe"
if exist "%WB_PYTHON%" (
    echo [INFO] Using WorkBuddy managed Python
    set "PYTHON_CMD=%WB_PYTHON%"
    goto check_deps
)

REM Priority 2: Use system Python
where python >nul 2>&1
if %errorlevel% equ 0 (
    echo [INFO] Using system Python
    set "PYTHON_CMD=python"
    goto check_deps
)

echo [ERROR] Python not found!
echo Please install Python 3.7+ and add it to PATH.
pause
exit /b 1

:check_deps
echo [1/3] Checking Python...
"%PYTHON_CMD%" --version
if %errorlevel% neq 0 (
    echo [ERROR] Python check failed!
    pause
    exit /b 1
)

echo.
echo [2/3] Checking dependencies...
"%PYTHON_CMD%" -c "import PIL, tkinter" 2>nul
if %errorlevel% neq 0 (
    echo [WARN] Dependencies missing, installing...
    echo This may take a minute...
    "%PYTHON_CMD%" -m pip install Pillow imageio pyscreeze
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install dependencies!
        pause
        exit /b 1
    )
    echo [OK] Dependencies installed
) else (
    echo [OK] Dependencies OK
)

echo.
echo [3/3] Checking FFmpeg...
if exist "%SCRIPT_DIR%ffmpeg.exe" (
    echo [OK] ffmpeg.exe found
) else (
    echo [WARN] ffmpeg.exe not found
    echo Screen recording will be unavailable.
)

echo.
echo ============================================
echo Starting application...
echo ============================================
echo.

REM Run with stderr captured to error.log for debugging
"%PYTHON_CMD%" -u "%SCRIPT_DIR%main.py" 2> "%SCRIPT_DIR%error.log"

set EXIT_CODE=%errorlevel%

if %EXIT_CODE% neq 0 (
    echo.
    echo [ERROR] Application exited with code %EXIT_CODE%
    echo.
    if exist "%SCRIPT_DIR%error.log" (
        echo Error details:
        type "%SCRIPT_DIR%error.log"
        echo.
        echo Full error log saved to: %SCRIPT_DIR%error.log
    )
    echo.
    echo Troubleshooting:
    echo 1. Run test_tkinter.py to check GUI environment
    echo 2. Run diagnose.py for full diagnostic
    echo.
    pause
    exit /b 1
)

endlocal
