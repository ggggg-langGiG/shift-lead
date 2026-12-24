# Standalone Windows build of Shift Lead: shared brief (shift boss)

Goal: a self-contained folder `C:\Users\justi\Desktop\Shift Lead Unreal\Shift Lead Standalone\` with its own exe, for the owner to test on this PC.
Workers report to the shift boss only.

## Order
1. In the REAL game: darken the lit panel at the hall inspection station (owner's decision, 24 Dec). Nothing else in the real game changes.
2. Then make the copy, cook and package, so the package includes it.

## Hard rules
- BUILD only. No upload, commit, push, publish, download or install. If something is missing that needs an install: stop and report.
- Only worker 5 runs Unreal, its build tools or the packaged game, one at a time.
- Before EVERY Unreal, build or packaged-game run: look for UnrealEditor*, ShiftLeadGame* or "Shift Lead*" processes we did not start. If there is one, wait. Never close it. Stop only our own, by process id.
- Test launches of the real game use -saveddirsuffix=Test.
- Do not cook, build or package in the real `ShiftLeadGame\`: that writes into the owner's Saved folder. Work in a copy: `build\standalone\src\ShiftLeadGame\` (Source, Config, Content, .uproject; not Saved, Binaries, Intermediate).
- Apart from step 1, the real ShiftLeadGame\ stays untouched. Play Shift Lead.bat, the owner's Saved, shift-lead\ and all other desktop folders stay untouched too.
- No other change to gameplay or looks.
- The packaged game's own save folder is probably %LOCALAPPDATA%\ShiftLeadGame. It did not exist on 24 Dec before this round. Tests must leave no save there. If it exists before one of our runs and we did not make it, it is the owner's: do not touch it, stop and report.
- Never print the SecurityToken, an email address or other private values: say "found in <file>".
- Test files go under build\standalone\, build\logs\standalone\, build\shots\standalone\. Never put test files inside "Shift Lead Standalone".
- Waits over about 2 minutes run in the background.

## Read from the code already (shift boss, 24 Dec)
- Shipping ignores -ExecCmds (UnrealEngine.cpp, about line 2542). SL.Play, SL.State, SL.Info, SL.Audit and SL.Look are compiled out of Shipping. SL.Start, SL.Chaos, SL.Fault, SL.Eye, SL.Mini, SL.MiniSolve, SL.Speed, SL.AutoFix, SL.RunShift, SL.Use, SL.Hop, SL.Screen, SL.Pieces, SL.VisualWall and sl.PeopleFill* are compiled in.
- Paths.cpp adds -saveddirsuffix= with no Shipping guard around it. That is read, not tried.
- No use of actor labels, WITH_EDITOR or mesh reading in our code. Pieces are found by actor tags and asset names; assets under /Game/ShiftLead/Plant through the asset registry.
- Window title: ProjectDisplayedTitle in [/Script/EngineSettings.GeneralProjectSettings], DefaultGame.ini.
- Not listed to always cook: /Game/ShiftLead/Materials (M_Solid, M_Clear, loaded by path), /Engine/BasicShapes.
