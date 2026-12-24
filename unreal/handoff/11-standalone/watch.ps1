# watch.ps1 -Out <file> [-Secs 40]: while the Shipping game runs, lists its DLLs, and every network connection or open port seen, once a second
param($Out,$Secs=40)
$net=@{}; $dll=@{}; $t=Get-Date
while(((Get-Date)-$t).TotalSeconds -lt $Secs){
  foreach($p in @(Get-Process 'ShiftLeadGame*','Shift Lead*' -ErrorAction SilentlyContinue)){
    try{ foreach($m in $p.Modules){ $dll[$m.FileName]=$m.FileVersionInfo.CompanyName } }catch{}
    foreach($c in @(Get-NetTCPConnection -OwningProcess $p.Id -ErrorAction SilentlyContinue)){ $net["TCP $($p.ProcessName) $($c.State) local $($c.LocalAddress):$($c.LocalPort) remote $($c.RemoteAddress):$($c.RemotePort)"]=1 }
    foreach($c in @(Get-NetUDPEndpoint -OwningProcess $p.Id -ErrorAction SilentlyContinue)){ $net["UDP $($p.ProcessName) local $($c.LocalAddress):$($c.LocalPort)"]=1 }
  }
  Start-Sleep 1
}
$(foreach($k in ($net.Keys|Sort-Object)){"NET $k"}; if(!$net.Count){'NET none seen'}; foreach($k in ($dll.Keys|Sort-Object)){"DLL $k | $($dll[$k])"})|Out-File $Out -Encoding utf8
