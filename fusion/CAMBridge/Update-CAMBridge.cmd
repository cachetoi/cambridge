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
echo Python 3 not found. Use the verified release ZIP manual installation instructions.
:done
set "RESULT=%ERRORLEVEL%"
popd
echo.
pause
exit /b %RESULT%
