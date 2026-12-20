# Shift Lead: take the other vehicles out of models\Characters\Car.glb (the car pack) into models\cars.glb.js (the parked cars), the one file the
# game reads (a double-clicked index.html can't read .glb files directly). Run it by double-clicking tools\make-cars.bat. Needs Chrome and the internet (it loads three.js to do the converting).
$root = Split-Path -Parent $PSScriptRoot
$chrome = @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe", "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe", "$env:LocalAppData\Google\Chrome\Application\chrome.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $chrome) { Write-Host 'Chrome not found.'; exit 1 }
$page = 'file:///' + ((Join-Path $PSScriptRoot 'make-cars.html') -replace '\\','/' -replace ' ','%20')
$tmp = Join-Path $env:TEMP 'shiftlead-make-cars'; New-Item -ItemType Directory -Force $tmp | Out-Null
$out = Join-Path $tmp 'out.html'
Write-Host 'Converting the cars (this takes a minute)...'
Start-Process -FilePath $chrome -ArgumentList '--headless=new','--allow-file-access-from-files',"--user-data-dir=$tmp\profile",'--virtual-time-budget=300000','--dump-dom',$page -RedirectStandardOutput $out -RedirectStandardError (Join-Path $tmp 'err.txt') -Wait -NoNewWindow
$html = [IO.File]::ReadAllText($out)
$m = [regex]::Match($html, 'B64\[([A-Za-z0-9+/=]+)\]B64')
$logm = [regex]::Match($html, '<pre id="log">([\s\S]*?)</pre>'); if ($logm.Success) { Write-Host $logm.Groups[1].Value }
if (-not $m.Success) { Write-Host 'It did not work: no model came out (see the lines above).'; exit 1 }
[IO.File]::WriteAllText((Join-Path $root 'models\cars.glb.js'), 'window.CARS_GLB_B64="' + $m.Groups[1].Value + '";')
Write-Host ('Made models\cars.glb.js (' + [Math]::Round($m.Groups[1].Length / 1MB, 1) + ' MB). Refresh the game in Chrome (F5).')
