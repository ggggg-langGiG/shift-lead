@echo off
rem Builds models\helper.glb.js: the crew's character (Helper Worker.fbx) with the same animations as the lead.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0make-worker.ps1" -Model "Helper Worker.fbx" -OutFile helper.glb.js -Var HELPER_GLB_B64
pause
