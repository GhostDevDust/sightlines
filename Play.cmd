@echo off
rem Plays Sightlines (Dealey Plaza, 22 Nov 1963) in a window.
start "" "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Sightlines.uproject" /Game/Sightlines/Maps/Lvl_Case -game -windowed -resx=1600 -resy=900 -unattended -case=JFK
