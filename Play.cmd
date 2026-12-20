@echo off
rem Plays Sightlines in a window: Play.cmd (Dealey Plaza, 22 Nov 1963) or Play.cmd Butler (Butler, PA, 13 Jul 2024).
set CASE=%1
if "%CASE%"=="" set CASE=JFK
start "" "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Sightlines.uproject" /Game/Sightlines/Maps/Lvl_Case -game -windowed -resx=1600 -resy=900 -unattended -case=%CASE%
