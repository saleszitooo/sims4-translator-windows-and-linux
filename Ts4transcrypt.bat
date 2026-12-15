@echo off
REM Descriptografa e mostra as chaves de API salvas (veja tools\ts4transcrypt.py).
REM Uso: Ts4transcrypt.bat -<usuario>_Apikeys_Crypted.TS4CRYPT
setlocal
set "HERE=%~dp0"
set "CODE=1"

if exist "%HERE%Ts4Transcrypt.exe" (
    "%HERE%Ts4Transcrypt.exe" %*
    set "CODE=%ERRORLEVEL%"
    goto :done
)

where python >nul 2>nul
if %ERRORLEVEL%==0 (
    python "%HERE%tools\ts4transcrypt.py" %*
    set "CODE=%ERRORLEVEL%"
    goto :done
)

where py >nul 2>nul
if %ERRORLEVEL%==0 (
    py "%HERE%tools\ts4transcrypt.py" %*
    set "CODE=%ERRORLEVEL%"
    goto :done
)

echo Python nao encontrado. Instale o Python ou use o executavel empacotado.

:done
if "%~1"=="" pause
exit /b %CODE%
