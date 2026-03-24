@echo off
chcp 65001 > nul
cd /d "%~dp0"

echo.

REM Проверяем существование виртуального окружения
if not exist ".venv\Scripts\activate.bat" (
    echo [OSHIBKA] Virtual environment .venv not found!
    echo Please create it with: python -m venv .venv
    pause
    exit /b 1
)

REM Активируем виртуальное окружение
call .venv\Scripts\activate.bat

REM Запускаем скрипт
python main.py 2>&1
set EXIT_CODE=%errorlevel%

REM Деактивируем виртуальное окружение
call .venv\Scripts\deactivate.bat 2>nul

echo.
echo Exit code: %EXIT_CODE%
if %EXIT_CODE% NEQ 0 (
    echo [OSHIBKA] Skript zavershilsya s oshibkoy!
) else (
    echo [OK] Skript zavershilsya uspeshno.
)
pause