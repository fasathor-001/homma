@echo off
echo 🚨 EMERGENCY STOP ACTIVATED
echo ===========================

:: Stop Python processes
echo Stopping trading bot...
taskkill /f /im python.exe >nul 2>&1

:: Create emergency stop flag
echo Creating emergency stop flag...
if not exist data mkdir data
echo EMERGENCY_STOP_ACTIVATED_%date%-%time% > data\emergency_stop.flag

:: Log the emergency stop
echo %date% %time%: EMERGENCY STOP ACTIVATED >> data\logs\emergency.log

echo ✅ EMERGENCY STOP COMPLETE
echo.
echo ⚠️  All trading activities have been stopped
echo ⚠️  No new trades will be executed
echo ⚠️  Manual intervention required to restart
echo.
echo To restart after emergency:
echo 1. Remove data\emergency_stop.flag
echo 2. Run: python start_production.py --recover
pause