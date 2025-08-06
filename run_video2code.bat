@echo off
REM === Video2Code Quick Start ===
echo.
echo Video2Code - Encode and Decode Video as Poster
echo ==============================================
echo.

REM Step 1: Ask for video file
set /p VIDEO=Enter the path to your video file (e.g. test_video.mp4): 

REM Step 2: Choose operation
echo.
echo What do you want to do?
echo   1. Analyze formats
echo   2. Encode as custom color grid
echo   3. Decode from poster (barcode_output/decoder.py)
set /p CHOICE=Enter 1, 2, or 3: 

if "%CHOICE%"=="1" (
    python video2code.py "%VIDEO%" --analyze
    pause
    exit /b
)
if "%CHOICE%"=="2" (
    python video2code.py "%VIDEO%" --format custom
    pause
    exit /b
)
if "%CHOICE%"=="3" (
    cd barcode_output
    python decoder.py
    pause
    exit /b
)
echo Invalid choice!
pause 