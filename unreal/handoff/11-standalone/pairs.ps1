# sheet.ps1 -Out name -Cols n -Names a,b,c [-W 800] [-X 0 -Y 0 -CW 2560 -CH 1440]   contact sheet of pictures in build/shots/fixes1 (crop X Y CW CH) -> build/shots/fixes1/sheets
param([string]$Out,[int]$Cols,[string]$Names,[int]$W=800,[int]$X=0,[int]$Y=0,[int]$CW=1270,[int]$CH=730)
Add-Type -AssemblyName System.Drawing; $d='C:/Users/justi/Desktop/Shift Lead Unreal/build/shots'; [void][IO.Directory]::CreateDirectory("$d/standalone/sheets"); $N=$Names.Split(','); $h=[int]($W*$CH/$CW)
$b=New-Object Drawing.Bitmap ($W*$Cols),($h*[math]::Ceiling($N.Count/$Cols)); $g=[Drawing.Graphics]::FromImage($b); $g.InterpolationMode='HighQualityBicubic'; $f=New-Object Drawing.Font 'Arial',16
for($i=0;$i -lt $N.Count;$i++){ $p=[Drawing.Image]::FromFile("$d/$($N[$i]).png"); $x0=($i%$Cols)*$W; $y0=[math]::Floor($i/$Cols)*$h; $g.DrawImage($p,(New-Object Drawing.Rectangle $x0,$y0,($W-4),($h-4)),(New-Object Drawing.Rectangle $X,$Y,$CW,$CH),'Pixel'); $g.DrawString($N[$i],$f,[Drawing.Brushes]::Red,$x0+4,$y0+4); $p.Dispose() }
$b.Save("$d/standalone/sheets/$Out.png"); $g.Dispose(); $b.Dispose()
