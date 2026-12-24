# joins work/mounts/fit_*_{a,b}.png into work/pylon_fit_sheet.png
Add-Type -AssemblyName System.Drawing
$d = Join-Path $PSScriptRoot '..\work\mounts'; $names = 'RocketPod1_single','Rocket2_4Pod','gun_12.7mm_pod','gun_20mm_pod','IRMS1_double','AGM1_double_compact','AGM_scanner1_double_compact','ATGM1_quad'
$cw = 450; $ch = 310; $bmp = New-Object Drawing.Bitmap ($cw*4), ($ch*4); $g = [Drawing.Graphics]::FromImage($bmp); $g.InterpolationMode = 'HighQualityBicubic'; $f = New-Object Drawing.Font 'Segoe UI', 13
for ($i = 0; $i -lt 8; $i++) { $k = 0; foreach ($t in 'a','b') { $p = Join-Path $d ("fit_{0}_{1}.png" -f $names[$i], $t); $x = (($i % 2)*2 + $k)*$cw; $y = [int][math]::Floor($i/2)*$ch
  if (Test-Path $p) { $im = [Drawing.Image]::FromFile($p); $g.DrawImage($im, $x, $y, $cw, $ch); $im.Dispose() }; $g.DrawString($names[$i], $f, [Drawing.Brushes]::Black, $x + 6, $y + 4); $k++ } }
$bmp.Save((Join-Path $PSScriptRoot '..\work\pylon_fit_sheet.png')); $g.Dispose(); $bmp.Dispose()
