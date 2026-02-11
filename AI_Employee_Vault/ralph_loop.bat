@echo off
setlocal enabledelayedexpansion

REM Ralph Wiggum Loop - Bronze Tier
REM Keeps Atlas working until tasks are complete

set TASK_DESCRIPTION=%1
set MAX_ITERATIONS=10
set ITERATION=0
set FOUND_MARKER=false

REM Create logs directory if it doesn't exist
if not exist "Logs" mkdir Logs

REM Get current date for log file
for /f "tokens=2 delims==" %%a in ('wmic OS Get localdatetime /value') do set "dt=%%a"
set "YY=%dt:~2,2%" & set "YYYY=%dt:~0,4%" & set "MM=%dt:~4,2%" & set "DD=%dt:~6,2%"
set "DATESTAMP=%YYYY%-%MM%-%DD%"

set LOG_FILE=Logs\ralph_loop_%DATESTAMP%.log

echo [%DATE% %TIME%] Starting Ralph Wiggum Loop for task: %TASK_DESCRIPTION% >> !LOG_FILE!

:loop
if !ITERATION! geq !MAX_ITERATIONS! (
    echo [%DATE% %TIME%] Maximum iterations reached (!MAX_ITERATIONS!). Exiting loop. >> !LOG_FILE!
    echo Maximum iterations reached. Exiting loop.
    exit /b 1
)

echo [%DATE% %TIME%] Iteration !ITERATION! - Running Claude with task: %TASK_DESCRIPTION% >> !LOG_FILE!
echo Iteration !ITERATION! - Running Claude...

REM Run Claude with the task description
REM Note: This assumes Claude is available as a command-line tool
REM In a real implementation, you would replace this with actual Claude invocation
echo Running Claude with task: %TASK_DESCRIPTION%

REM For demonstration purposes, we'll simulate Claude output
REM In a real implementation, this would be replaced with actual Claude execution
REM For example: claude --task "%TASK_DESCRIPTION%" --output claude_output.txt
REM Here we'll simulate the output for testing purposes

REM Simulate Claude execution with timeout
REM In a real implementation, you would use the actual Claude command
REM For now, we'll create a temporary output file with sample content
(
    echo Processing task: %TASK_DESCRIPTION%
    echo Analyzing items in /Needs_Action/
    echo Creating plans as needed
    echo Updating dashboard
    REM Uncomment the next line when task is complete
    REM echo ^<promise^>TASK_COMPLETE^</promise^>
) > claude_output_temp.txt

REM Check if the completion marker exists in the output
findstr /C:"<promise>TASK_COMPLETE</promise>" claude_output_temp.txt >nul
if %errorlevel%==0 (
    set FOUND_MARKER=true
    echo [%DATE% %TIME%] Task completion marker found! >> !LOG_FILE!
    echo Task completion marker found!
    del claude_output_temp.txt
    goto :complete
) else (
    echo [%DATE% %TIME%] Task completion marker NOT found. Continuing loop... >> !LOG_FILE!
    echo Task not complete, continuing loop...
    set /a ITERATION+=1
    timeout /t 5 /nobreak >nul
    goto :loop
)

:complete
echo [%DATE% %TIME%] Ralph Wiggum Loop completed successfully for task: %TASK_DESCRIPTION% >> !LOG_FILE!
echo Ralph Wiggum Loop completed successfully!
del claude_output_temp.txt
exit /b 0