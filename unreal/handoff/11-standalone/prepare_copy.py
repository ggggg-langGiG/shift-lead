"""Settings of the standalone copy only (build/standalone/src/ShiftLeadGame). Can be run again."""
import re, json
D='C:/Users/justi/Desktop/Shift Lead Unreal/build/standalone/src/ShiftLeadGame'; S='C:/Users/justi/Desktop/Shift Lead Unreal/ShiftLeadGame'
g=open(S+'/Config/DefaultGame.ini',encoding='utf-8-sig').read()
g=g.replace('ProjectName=Third Person BP Game Template','ProjectName=Shift Lead\nProjectDisplayedTitle=NSLOCTEXT("[/Script/EngineSettings]", "SLTitle", "Shift Lead")')
g=g.rstrip()+'\n'+'\n'.join(['+DirectoriesToAlwaysCook=(Path="/Game/ShiftLead/Materials")','+DirectoriesToAlwaysCook=(Path="/Game/ShiftLead/Tags")','+DirectoriesToAlwaysCook=(Path="/Engine/BasicShapes")','+MapsToCook=(FilePath="/Game/ShiftLead/Lvl_Plant")','bCookAll=False','bCookMapsOnly=False','BuildConfiguration=PPBC_Shipping','IncludePrerequisites=True','IncludeAppLocalPrerequisites=True','IncludeCrashReporter=False','IncludeDebugFiles=False','ForDistribution=False'])+'\n'
open(D+'/Config/DefaultGame.ini','w',encoding='utf-8',newline='\n').write(g)
e=open(S+'/Config/DefaultEngine.ini',encoding='utf-8-sig').read()
e2=re.sub(r'\[/Script/AndroidFileServerEditor\.AndroidFileServerRuntimeSettings\][^\[]*','',e); assert e2!=e and 'SecurityToken' not in e2
open(D+'/Config/DefaultEngine.ini','w',encoding='utf-8',newline='\n').write(e2.rstrip()+'\n')
u=json.load(open(S+'/ShiftLeadGame.uproject',encoding='utf-8-sig')); u['Plugins'].append({'Name':'AndroidFileServer','Enabled':False}); json.dump(u,open(D+'/ShiftLeadGame.uproject','w',newline='\n'),indent='\t')
print('settings written, token in the copy:', any('SecurityToken' in open(f'{D}/Config/{f}',encoding='utf-8-sig').read() for f in ('DefaultEngine.ini','DefaultGame.ini')))
