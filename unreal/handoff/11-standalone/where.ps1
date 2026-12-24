# where.ps1 -Label x -Flags "..." [-Seconds 45]   starts the packaged exe, closes OUR process, lists every file written meanwhile
param([string]$Label,[string]$Flags,[int]$Seconds=45,[string]$Dir='C:\Users\justi\Desktop\Shift Lead Unreal\build\standalone\out\Windows')
$open=Get-Process | Where-Object { $_.Name -match '^(UnrealEditor|ShiftLeadGame|Shift Lead)' }; if($open){ "NOT STARTED, open already: $($open.Name)"; exit 9 }
$t=(Get-Date).AddSeconds(-1); $p=Start-Process "$Dir\Shift Lead.exe" -ArgumentList $Flags -PassThru; Start-Sleep $Seconds
$kids=Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^(ShiftLeadGame|Shift Lead|CrashReport)' }; $kids | ForEach-Object { "running: $($_.ProcessId) parent $($_.ParentProcessId) $($_.Name) mem $([int]($_.WorkingSetSize/1MB)) MB | $($_.CommandLine)" }
"starter $($p.Id) ended early: $($p.HasExited)"
foreach($k in $kids){ if($k.ProcessId -eq $p.Id -or $k.ParentProcessId -eq $p.Id){ Stop-Process -Id $k.ProcessId -Force -ErrorAction SilentlyContinue } }; Start-Sleep 2
"== files written since the start"
$roots=@($env:LOCALAPPDATA,$env:APPDATA,"$env:USERPROFILE\Documents","$env:USERPROFILE\Saved Games","$env:USERPROFILE\AppData\LocalLow",$Dir,'C:\ProgramData')
foreach($r in $roots){ Get-ChildItem $r -Recurse -File -Force -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $t -and $_.FullName -match 'Shift|Unreal|Epic|D3DS|NVIDIA|CrashReport' } | ForEach-Object { "$($_.Length) $($_.FullName)" } }
"== folders"; Get-ChildItem $env:LOCALAPPDATA -Directory | Where-Object { $_.CreationTime -gt $t } | ForEach-Object FullName; "left running: $((Get-Process | Where-Object { $_.Name -match '^(ShiftLeadGame|Shift Lead|CrashReport)' }).Id)"
