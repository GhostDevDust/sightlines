# Builds the Sightlines materials and the empty case level headless:  Tools\assets.ps1
$p = Split-Path $PSScriptRoot -Parent
& "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$p\Sightlines.uproject" `
  -run=pythonscript -script="$p\Tools\sl_assets.py" -unattended -nosplash -nullrhi -stdout 2>&1 |
  Select-String -Pattern 'assets built|LogPython: Error|Error:|Traceback|File "' |
  ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' }
