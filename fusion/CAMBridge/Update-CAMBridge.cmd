@echo off
setlocal
rem Working directory must be outside the add-in folder for the directory swap.
pushd "%TEMP%"
where py.exe >nul 2>&1
if not errorlevel 1 (
    py -3 "%~dp0update.py" %*
    goto done
)
where python.exe >nul 2>&1
if not errorlevel 1 (
    python "%~dp0update.py" %*
    goto done
)
echo Python 3 not found. Download and extract the Windows setup ZIP from:
echo https://github.com/cachetoi/cambridge/releases/latest
echo Then double-click Install-CAMBridge.cmd.
start "" "https://github.com/cachetoi/cambridge/releases/latest"
:done
set "RESULT=%ERRORLEVEL%"
popd
echo.
pause
exit /b %RESULT%
