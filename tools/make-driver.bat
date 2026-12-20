@echo off
rem Builds models\driver.glb.js: the forklift driver (Forklift Driver.fbx) with his seated Driving clip (named Drive).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0make-worker.ps1" -Model "Forklift Driver.fbx" -OutFile driver.glb.js -Var DRIVER_GLB_B64 -Clips "Drive=Driving .fbx"
pause
