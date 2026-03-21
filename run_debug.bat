@echo off
chcp 65001 > nul
cd /d "%~dp0"

echo.
python main.py 2>&1
set EXIT_CODE=%errorlevel%

echo.
echo Exit code: %EXIT_CODE%
if %EXIT_CODE% NEQ 0 (
    echo [OSHIBKA] Skript zavershilsya s oshibkoy!
) else (
    echo [OK] Skript zavershilsya uspeshno.
)
pause
