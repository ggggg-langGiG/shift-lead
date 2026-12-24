# build.ps1 -Config Shipping|Development [-SkipCook]    packages the copy in build\standalone\src, never the real game
param([string]$Config='Shipping',[switch]$SkipCook)
$R='C:\Users\justi\Desktop\Shift Lead Unreal'; $E='C:\Users\justi\Epic Games\UE_5.9\Engine'
$open=Get-Process | Where-Object { $_.Name -match '^(UnrealEditor|ShiftLeadGame|Shift Lead)' }; if($open){ "NOT STARTED, open already: $($open.Name)"; exit 9 }
$out= if($Config -eq 'Shipping'){"$R\build\standalone\out"}else{"$R\build\standalone\dev"}
$cook= if($SkipCook){'-skipcook'}else{'-cook'}
$a=@('BuildCookRun',"-project=$R\build\standalone\src\ShiftLeadGame\ShiftLeadGame.uproject",'-noP4','-utf8output','-unattended','-platform=Win64',"-clientconfig=$Config",'-target=ShiftLeadGame','-build',$cook,'-map=/Game/ShiftLead/Lvl_Plant','-stage','-pak','-iostore','-compressed','-package','-prereqs',"-applocaldirectory=$E\Binaries\ThirdParty\AppLocalDependencies",'-nodebuginfo','-archive',"-archivedirectory=$out")
"RunUAT.bat " + (($a | ForEach-Object { if($_ -match ' '){"`"$_`""}else{$_} }) -join ' ')
Get-Date; & "$E\Build\BatchFiles\RunUAT.bat" @a *> "$R\build\logs\standalone\build_$Config.log"; "exit $LASTEXITCODE"; Get-Date
