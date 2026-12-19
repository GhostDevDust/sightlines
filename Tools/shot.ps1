# Runs Sightlines in a window with scripted console commands, then quits.
#   Tools\shot.ps1 -Cmds "sl.After 8 sl.Frame 210,sl.After 9 sl.Shot a,sl.After 10 quit" [-Res 1600x900] [-Wait 120] [-Case JFK]
param([string]$Cmds, [string]$Res = '1600x900', [int]$Wait = 150, [string]$Case = 'JFK')
$p = Split-Path $PSScriptRoot -Parent
$w, $h = $Res -split 'x'
Remove-Item "$p\Saved\Logs\Sightlines.log" -ErrorAction SilentlyContinue
$proc = Start-Process -PassThru "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe" `
  -ArgumentList "`"$p\Sightlines.uproject`"", '/Game/Sightlines/Maps/Lvl_Case', '-game', '-unattended', '-windowed', "-resx=$w", "-resy=$h", '-nosplash', "-case=$Case", "-ExecCmds=`"$Cmds`""
if (-not $proc.WaitForExit($Wait * 1000)) { Stop-Process -Id $proc.Id -Force; Write-Output "timed out, killed" }
Get-ChildItem "$p\Saved\Screenshots" -Filter *.png -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 8 | ForEach-Object { $_.FullName }
