Add-Type -AssemblyName System.Drawing
$P='C:\Users\user\Desktop\KiowaMod\work\fpt'; $O='C:\Users\user\Desktop\KiowaMod\work'
function New-Canvas($w,$h){ $b=New-Object Drawing.Bitmap $w,$h; $g=[Drawing.Graphics]::FromImage($b); $g.SmoothingMode='AntiAlias'; $g.InterpolationMode='HighQualityBicubic'; $g.TextRenderingHint='AntiAliasGridFit'; $g.Clear([Drawing.Color]::FromArgb(24,27,31)); return @($b,$g) }
$white=New-Object Drawing.SolidBrush ([Drawing.Color]::FromArgb(236,239,242)); $dim=New-Object Drawing.SolidBrush ([Drawing.Color]::FromArgb(165,173,182))
$HF=New-Object Drawing.Font 'Segoe UI Semibold',30,([Drawing.FontStyle]::Regular),([Drawing.GraphicsUnit]::Pixel); $M=New-Object Drawing.Font 'Segoe UI',24,([Drawing.FontStyle]::Regular),([Drawing.GraphicsUnit]::Pixel); $L=New-Object Drawing.Font 'Segoe UI Semibold',23,([Drawing.FontStyle]::Regular),([Drawing.GraphicsUnit]::Pixel)
$mid=New-Object Drawing.StringFormat; $mid.Alignment='Center'; $mid.LineAlignment='Center'
# ---- 1: internals beside the vanilla helicopters
$rows=@(@('engine','Engine'),@('gear','Gearbox / centre'),@('tail','Tail boom'),@('bay','Equipment bay'),@('nose','Nose / cockpit break')); $cols=@(@('k_','Kiowa (ours)'),@('v_a_','Chicane'),@('v_u_','Ibis'))
$lw=230; $cw=760; $ch=500; $top=64; $c=New-Canvas ($lw+3*$cw+16) ($top+5*($ch+8)); $b=$c[0]; $g=$c[1]
for($i=0;$i -lt 3;$i++){ $g.DrawString($cols[$i][1],$HF,$white,(New-Object Drawing.RectangleF ($lw+$i*($cw+8)),0,$cw,$top),$mid) }
for($r=0;$r -lt 5;$r++){ $y=$top+$r*($ch+8); $g.DrawString($rows[$r][1],$HF,$white,(New-Object Drawing.RectangleF 8,$y,($lw-16),$ch),$mid)
  for($i=0;$i -lt 3;$i++){ $im=[Drawing.Image]::FromFile("$P\fp_$($cols[$i][0])c_$($rows[$r][0]).png"); $g.DrawImage($im,$lw+$i*($cw+8),$y,$cw,$ch); $im.Dispose() } }
$g.Dispose(); $b.Save("$O\compare_internals.png"); $b.Dispose()
# ---- 2: every part that can come off
$im=[Drawing.Image]::FromFile("$P\explode.png"); $j=Get-Content "$P\explode.json" -Raw | ConvertFrom-Json; $b=New-Object Drawing.Bitmap $im.Width,$im.Height; $g=[Drawing.Graphics]::FromImage($b); $g.SmoothingMode='AntiAlias'; $g.TextRenderingHint='AntiAliasGridFit'; $g.DrawImage($im,0,0,$im.Width,$im.Height); $im.Dispose()
$pen=New-Object Drawing.Pen ([Drawing.Color]::FromArgb(200,214,222,230)),2; $back=New-Object Drawing.SolidBrush ([Drawing.Color]::FromArgb(205,20,23,27))
$set=Get-Content "$P\labels.json" -Raw | ConvertFrom-Json
foreach($q in $set){ $ax=$q.ax; $ay=$q.ay; $z=$g.MeasureString($q.t,$L); $w=$z.Width+12; $h=$z.Height+4; $cx=$q.lx; $cy=$q.ly
  $g.DrawLine($pen,[single]$ax,[single]$ay,[single]$cx,[single]$cy); $g.FillEllipse($white,[single]($ax-4),[single]($ay-4),8,8); $r=New-Object Drawing.RectangleF ($cx-$w/2),($cy-$h/2),$w,$h; $g.FillRectangle($back,$r); $g.DrawString($q.t,$L,$white,$r,$mid)
  if($r.Left -lt 0 -or $r.Top -lt 0 -or $r.Right -gt $b.Width -or $r.Bottom -gt $b.Height){ "CLIPPED $($q.t)" } }
$g.DrawString('Everything that can break off',$HF,$white,40,30); $g.Dispose(); $b.Save("$O\part_out.png"); $b.Dispose(); 'collage ok'
