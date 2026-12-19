# Compiles the Sightlines editor target:  Tools\build.ps1
$p = Split-Path $PSScriptRoot -Parent
& "C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat" SightlinesEditor Win64 Development "-Project=$p\Sightlines.uproject" -WaitMutex -NoHotReloadFromIDE 2>&1 |
  Select-String -Pattern 'error|warning C|Result:|Total execution|Building ' | ForEach-Object { $_.Line }
