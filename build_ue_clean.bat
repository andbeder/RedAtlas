@echo off
echo Building UE Plugin...
"C:\Program Files\Epic Games\UE_5.5\Engine\Build\BatchFiles\Build.bat" RedHeroEditor Win64 Development "C:\Users\andbe\Documents\Unreal Projects\RedHero\RedHero.uproject" -waitmutex 2>&1
echo Build completed with exit code: %ERRORLEVEL%
