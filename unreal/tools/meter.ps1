# meter.ps1 <seconds>   reads how loud each UnrealEditor is at the Windows mixer (changes nothing). If anything at all is heard, that Unreal is stopped.
param([int]$Secs = 60)
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices;
[ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class MMDE {}
[Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IEnum { int a(); int GetDefaultAudioEndpoint(int f, int r, out IDev d); }
[Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IDev { int Activate(ref Guid i, int c, IntPtr p, [MarshalAs(UnmanagedType.IUnknown)] out object o); }
[Guid("77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IMgr { int a(); int b(); int GetSessionEnumerator(out ISesEnum e); }
[Guid("E2F5BB11-0570-40CA-ACDD-3AA01277DEE8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface ISesEnum { int GetCount(out int n); int GetSession(int i, out ISes s); }
[Guid("BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface ISes { int GetState(out int s); int b(); int c(); int d(); int e(); int f(); int g(); int h(); int i(); int j(); int k(); int GetProcessId(out uint p); }
[Guid("C02216F6-8C67-4B5B-9D00-D008E73E0064"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IMeter { int GetPeakValue(out float v); }
public static class Meter { public static string Read() {
  IDev d; ((IEnum)(new MMDE())).GetDefaultAudioEndpoint(0, 1, out d); object o; Guid g = typeof(IMgr).GUID; d.Activate(ref g, 23, IntPtr.Zero, out o); ISesEnum e; ((IMgr)o).GetSessionEnumerator(out e); int n; e.GetCount(out n); string r = "";
  for (int i = 0; i < n; i++) { ISes s; e.GetSession(i, out s); uint p; s.GetProcessId(out p); int st; s.GetState(out st); float v; ((IMeter)s).GetPeakValue(out v); r += p + ":" + st + ":" + v.ToString(System.Globalization.CultureInfo.InvariantCulture) + " "; }
  return r; } }
"@
$end = (Get-Date).AddSeconds($Secs); $n = 0; $active = 0; $max = 0.0
while ((Get-Date) -lt $end) {
  $ids = @(Get-Process UnrealEditor -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
  foreach ($x in ([Meter]::Read() -split ' ')) { if (-not $x) { continue }; $p = $x -split ':'; if ($ids -contains [int]$p[0]) { $n++; if ($p[1] -eq '1') { $active++ }; $v = [double]::Parse($p[2], [Globalization.CultureInfo]::InvariantCulture); if ($v -gt $max) { $max = $v }; if ($v -gt 0.00002) { Stop-Process -Id ([int]$p[0]) -Force; "HEARD $v : stopped $($p[0])"; exit 3 } } }
  Start-Sleep -Milliseconds 30
}
"meter: $n readings of Unreal, $active while its sound stream was open, loudest $max"
