# Like shot.ps1 but parks the window in the top-left corner (away from the user's mouse) for input tests.
param([string]$Cmds, [string]$Res = '1600x900', [int]$Wait = 150, [string]$Case = 'JFK')
$p = Split-Path $PSScriptRoot -Parent
$w, $h = $Res -split 'x'
Remove-Item "$p\Saved\Logs\Sightlines.log" -ErrorAction SilentlyContinue
$proc = Start-Process -PassThru "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList "`"$p\Sightlines.uproject`"", '/Game/Sightlines/Maps/Lvl_Case', '-game', '-unattended', '-windowed', "-resx=$w", "-resy=$h", '-WinX=0', '-WinY=0', '-nosplash', "-case=$Case", "-ExecCmds=`"$Cmds`""
if (-not $proc.WaitForExit($Wait * 1000)) { Stop-Process -Id $proc.Id -Force; Write-Output "timed out, killed" }
Get-ChildItem "$p\Saved\Screenshots" -Filter *.png -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 8 | ForEach-Object { $_.FullName }
