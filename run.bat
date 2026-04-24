@echo off
chcp 65001 >nul 2>&1
REM =============================================================================
REM QC Rule Drift Miner - Windows Quick Run Script
REM =============================================================================
REM Usage:
REM   run.bat [audit_log_path] [issues_path] [output_dir]
REM
REM Examples:
REM   run.bat data\samples\sample_audit_log.csv data\samples\sample_issues.csv output
REM   run.bat data/samples/sample_audit_log.csv data/samples/sample_issues.csv output
REM =============================================================================

setlocal EnableDelayedExpansion

REM Function to convert backslashes to forward slashes
set "AUDIT_LOG=%~1"
set "ISSUES=%~2"
set "OUTPUT_DIR=%~3"

REM If no arguments provided, use sample data
if "%AUDIT_LOG%"=="" (
    set "AUDIT_LOG=data/samples/sample_audit_log.csv"
)
if "%ISSUES%"=="" (
    set "ISSUES=data/samples/sample_issues.csv"
)
if "%OUTPUT_DIR%"=="" (
    set "OUTPUT_DIR=output"
)

REM Get script directory
set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

REM Convert backslashes to forward slashes for cross-shell compatibility
set "AUDIT_LOG=%AUDIT_LOG:\=/%"
set "ISSUES=%ISSUES:\=/%"
set "OUTPUT_DIR=%OUTPUT_DIR:\=/%"

echo =============================================================================
echo QC Rule Drift Miner
echo =============================================================================
echo.
echo [Config]
echo   Audit Log: %AUDIT_LOG%
echo   Issues: %ISSUES%
echo   Output: %OUTPUT_DIR%
echo.

REM Check Python availability
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found or not in PATH
    exit /b 1
)

REM Check Node.js availability
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found or not in PATH
    exit /b 1
)

REM Create output directory
if not exist "%OUTPUT_DIR%" (
    mkdir "%OUTPUT_DIR%"
)

REM Run Python analysis
echo [Step 1/2] Running Python analysis engine...
echo.

python -m qc_rule_drift.main ^
    --audit-log "%AUDIT_LOG%" ^
    --issues "%ISSUES%" ^
    --output "%OUTPUT_DIR%" ^
    --format json

if errorlevel 1 (
    echo.
    echo [ERROR] Python analysis failed
    exit /b 1
)

echo.
echo [Step 2/2] Running Node.js CLI reporter...
echo.

REM Check if Node.js CLI is compiled
if not exist "src\ts\dist\cli.js" (
    echo [WARNING] Node.js CLI not compiled, building...
    cd src\ts
    call npm run build
    cd ..\..
)

REM Run Node.js CLI
node src\ts\dist\cli.js --audit-log "%AUDIT_LOG%" --issues "%ISSUES%" --output "%OUTPUT_DIR%"

if errorlevel 1 (
    echo.
    echo [ERROR] Node.js CLI execution failed
    exit /b 1
)

echo.
echo =============================================================================
echo Analysis complete! Output files in: %OUTPUT_DIR%
echo =============================================================================
echo.
echo Generated reports:
if exist "%OUTPUT_DIR%/qc_drift_report.html" (
    echo   - HTML Report: %OUTPUT_DIR%/qc_drift_report.html
)
if exist "%OUTPUT_DIR%/analysis_result.json" (
    echo   - JSON Result: %OUTPUT_DIR%/analysis_result.json
)
echo.

endlocal
exit /b 0
