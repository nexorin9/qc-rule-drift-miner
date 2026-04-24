@echo off
REM Build script for qc-rule-drift-miner TypeScript/Node.js CLI
echo Building TypeScript...
npx tsc
if %ERRORLEVEL% NEQ 0 (
    echo Build failed!
    exit /b %ERRORLEVEL%
)
echo Build successful!
echo.
echo Output files are in dist/
dir dist\
exit /b 0