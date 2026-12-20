# Shift Lead: turn models\worker.glb (and models\anims.glb, if there) into .js files the game can load
# from a double-clicked index.html (Chrome won't let a file:// page read a .glb directly).
# Run it by double-clicking tools\make-model.bat. Run it again whenever you swap the .glb.
$root = Split-Path -Parent $PSScriptRoot
foreach ($p in @(@('worker.glb','worker.glb.js','WORKER_GLB_B64'), @('anims.glb','anims.glb.js','WORKER_ANIMS_B64'))) {
  $src = Join-Path $root ('models\' + $p[0]); $dst = Join-Path $root ('models\' + $p[1])
  if (Test-Path $src) {
    $b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($src))
    [IO.File]::WriteAllText($dst, 'window.' + $p[2] + '="' + $b64 + '";')
    Write-Host ('Made models\' + $p[1] + ' from models\' + $p[0] + ' (' + [Math]::Round((Get-Item $src).Length / 1MB, 1) + ' MB)')
  } else {
    [IO.File]::WriteAllText($dst, '// Placeholder: no models\' + $p[0] + '. tools\make-model.bat replaces this file (see models\README.txt).')
    if ($p[0] -eq 'worker.glb') { Write-Host 'No models\worker.glb found: the game uses its built-in worker. Put the downloaded .glb there (named worker.glb) and run this again.' }
  }
}
Write-Host 'Done. Refresh the game in Chrome (F5).'
