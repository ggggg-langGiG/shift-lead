# sheet.ps1 <out> <columns> <names...>   puts pictures from build/shots side by side in one
param([string]$Out,[int]$Cols,[string[]]$Names)
Add-Type -AssemblyName System.Drawing
$d='C:/Users/justi/Desktop/Shift Lead Unreal/build/shots'; $w=800; $h=460; $rows=[math]::Ceiling($Names.Count/$Cols)
$b=New-Object Drawing.Bitmap ($w*$Cols),($h*$rows); $g=[Drawing.Graphics]::FromImage($b); $g.InterpolationMode='HighQualityBicubic'; $f=New-Object Drawing.Font 'Arial',18
for($i=0;$i -lt $Names.Count;$i++){ $p=[Drawing.Image]::FromFile("$d/$($Names[$i]).png"); $x=($i%$Cols)*$w; $y=[math]::Floor($i/$Cols)*$h; $g.DrawImage($p,$x,$y,$w-4,$h-4); $g.DrawString($Names[$i],$f,[Drawing.Brushes]::Red,$x+6,$y+6); $p.Dispose() }
$b.Save("$d/$Out.png"); $g.Dispose(); $b.Dispose()
