# usage: powershell -NoProfile -ExecutionPolicy Bypass -File winocr.ps1 <png_dir> <out_txt>
# OCRs every p####.png in png_dir (sorted) with the built-in Windows.Media.Ocr engine and writes
# one text file with "===== PAGE n =====" markers. Windows PowerShell 5.1 (WinRT interop).
param([string]$PngDir, [string]$OutTxt)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics, ContentType = WindowsRuntime]
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-WinRt($op, [Type]$t) {
    $task = $asTaskGeneric.MakeGenericMethod($t).Invoke($null, @($op))
    $task.Wait(-1) | Out-Null
    return $task.Result
}
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) { Write-Error 'No OCR engine for user profile languages'; exit 1 }
$sb = New-Object System.Text.StringBuilder
$files = Get-ChildItem -Path $PngDir -Filter 'p*.png' | Sort-Object Name
foreach ($f in $files) {
    $n = [int]($f.BaseName.Substring(1))
    $file = Wait-WinRt ([Windows.Storage.StorageFile]::GetFileFromPathAsync($f.FullName)) ([Windows.Storage.StorageFile])
    $stream = Wait-WinRt ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Wait-WinRt ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bmp = Wait-WinRt ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $res = Wait-WinRt ($engine.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
    [void]$sb.AppendLine("===== PAGE $n =====")
    foreach ($line in $res.Lines) { [void]$sb.AppendLine($line.Text) }
    $stream.Dispose()
}
[System.IO.File]::WriteAllText($OutTxt, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))
Write-Output ("ocr pages: " + $files.Count + " -> " + $OutTxt)
