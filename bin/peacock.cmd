@echo off
setlocal EnableDelayedExpansion
set "ROOT=%~dp0.."
set "BIN=%ROOT%\build\native\peacock.exe"
if not exist "%BIN%" (
    make -C "%ROOT%" -f bootstrap\Makefile tools
    if errorlevel 1 exit /b %errorlevel%
)
rem The compiled runtime reserves --grant/--root in argv for its own host
rem sandbox policy, so for run-family commands those legacy spellings are
rem translated to the driver's --capability/--sandbox-root before exec.
set "ARGS="
set "SEEN="
set "SKIP="
for %%A in (%*) do (
    set "T=%%~A"
    if defined SKIP (
        set "ARGS=!ARGS! "!T!""
        set "SKIP="
    ) else if not defined SEEN (
        set "ARGS=!ARGS! "!T!""
        if "!T!"=="--sankalak" set "SKIP=1"
        if "!T!"=="--vm" set "SKIP=1"
        if "!T!"=="run" set "SEEN=1"
        if "!T!"=="train" set "SEEN=1"
        if "!T!"=="infer" set "SEEN=1"
        if "!T!"=="agent" set "SEEN=1"
        if "!T!"=="scene" set "SEEN=1"
    ) else if "!T!"=="--grant" (
        set "ARGS=!ARGS! "--capability""
    ) else if "!T!"=="--root" (
        set "ARGS=!ARGS! "--sandbox-root""
    ) else if "!T:~0,8!"=="--grant=" (
        set "ARGS=!ARGS! "--capability" "!T:~8!""
    ) else if "!T:~0,7!"=="--root=" (
        set "ARGS=!ARGS! "--sandbox-root" "!T:~7!""
    ) else (
        set "ARGS=!ARGS! "!T!""
    )
)
if "!ARGS!"=="--sankalak" (set "HASSANK=1")
echo !ARGS! | findstr /C:"--sankalak" >nul || set "ARGS= "--sankalak" "%ROOT%\build\native\sankalak.exe"!ARGS!"
echo !ARGS! | findstr /C:"--vm" >nul || set "ARGS= "--vm" "%ROOT%\build\native\peacockvm.exe"!ARGS!"
rem The runtime enables loopback servers only with --listen in argv.
set "SERVING="
for %%A in (%*) do (
    if /I "%%~A"=="--serve" set "SERVING=1"
    if /I "%%~A"=="--ui-serve" set "SERVING=1"
)
if defined SERVING set "ARGS= "--listen"!ARGS!"
"%BIN%" !ARGS!
exit /b %ERRORLEVEL%
