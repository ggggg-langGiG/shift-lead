# Packs the .mp3 files in the Music folder into one .js file per radio station:
#   Music\music-rock.js, music-house.js, music-jazz.js, music-lofi.js
# each one adding (window.MUSIC_ST = window.MUSIC_ST || {}).<station> = [{n: name, b: base64}, ...].
# The station comes from the file name (any case): "rock" -> rock, "house" -> house, "jazz" -> jazz,
# "lofi" or "lo-fi" -> lofi. Anything else is skipped with a warning. A station with no tracks gets no file
# (an old one is deleted), and the old single Music\music.js is deleted (these replace it).
# A double-clicked index.html (file://) can't read an .mp3 itself, but it can load a .js file: same trick as
# models/*.glb.js. Run tools\make-music.bat again whenever you add, remove or change a track.
$root = Split-Path -Parent $PSScriptRoot
$dir = Join-Path $root 'Music'
$keys = @('rock', 'house', 'jazz', 'lofi')
$files = Get-ChildItem -Path $dir -Filter *.mp3 | Sort-Object Name
if (-not $files) { Write-Host "No .mp3 files in $dir"; exit 1 }

$groups = @{}
foreach ($k in $keys) { $groups[$k] = New-Object System.Collections.ArrayList }
foreach ($f in $files) {
  $nm = $f.BaseName.ToLower()
  $k = $null
  if ($nm.Contains('rock')) { $k = 'rock' }
  elseif ($nm.Contains('house')) { $k = 'house' }
  elseif ($nm.Contains('jazz')) { $k = 'jazz' }
  elseif ($nm.Contains('lofi') -or $nm.Contains('lo-fi')) { $k = 'lofi' }
  if ($null -eq $k) { Write-Warning ("Skipped {0}: name has no rock / house / jazz / lofi in it" -f $f.Name); continue }
  [void]$groups[$k].Add($f)
}

$enc = New-Object System.Text.UTF8Encoding $false
foreach ($k in $keys) {
  $out = Join-Path $dir ("music-{0}.js" -f $k)
  $list = $groups[$k]
  if ($list.Count -eq 0) {
    if (Test-Path $out) { Remove-Item $out -Force; Write-Host "No $k tracks: deleted $out" }
    else { Write-Host "No $k tracks" }
    continue
  }
  # Natural order so "Jazz 10" would come after "Jazz 9".
  $list = $list | Sort-Object { [regex]::Replace($_.BaseName, '\d+', { $args[0].Value.PadLeft(8, '0') }) }
  $w = New-Object System.IO.StreamWriter($out, $false, $enc)
  $w.Write("// made by tools/make-music.bat from the .mp3 files in this folder: don't edit by hand`n")
  $w.Write("(window.MUSIC_ST=window.MUSIC_ST||{}).$k=[`n")
  $first = $true
  foreach ($f in $list) {
    $b = [Convert]::ToBase64String([IO.File]::ReadAllBytes($f.FullName))
    $n = $f.BaseName.Replace('\', '\\').Replace('"', '\"')
    if (-not $first) { $w.Write(",`n") }
    $w.Write("{n:`"$n`",b:`"$b`"}")
    $first = $false
    Write-Host ("  [{0}] packed {1} ({2:N1} MB)" -f $k, $f.Name, ($f.Length / 1MB))
  }
  $w.Write("];`n")
  $w.Close()
  Write-Host ("Wrote {0}: {1} tracks, {2:N1} MB" -f $out, $list.Count, ((Get-Item $out).Length / 1MB))
}

$old = Join-Path $dir 'music.js'
if (Test-Path $old) { Remove-Item $old -Force; Write-Host "Deleted the old $old (replaced by the station files)" }
Write-Host "Done. Refresh the game to hear it."
