Add-Type -AssemblyName System.Drawing
$W='C:\Users\user\Desktop\KiowaMod\work'; $rows=@(@('Kiowa','OH-58D Kiowa','524 triangles, 19 shells','247 m'),@('Chicane','SAH-46 Chicane (game)','548 triangles, 27 shells','358 m'),@('Ibis','UH-90 Ibis (game)','482 triangles, 30 shells','254 m'))
$cw=560;$ch=350;$lw=0;$top=96;$rh=$ch+44; $tw=$cw*3+340; $th=$top+$rh*3+10
$b=New-Object Drawing.Bitmap $tw,$th; $g=[Drawing.Graphics]::FromImage($b); $g.Clear([Drawing.Color]::FromArgb(24,27,31)); $g.InterpolationMode='HighQualityBicubic'; $g.TextRenderingHint='AntiAliasGridFit'
$fT=New-Object Drawing.Font 'Segoe UI Semibold',22; $fL=New-Object Drawing.Font 'Segoe UI Semibold',14; $fS=New-Object Drawing.Font 'Segoe UI',12; $wh=[Drawing.Brushes]::White; $gr=New-Object Drawing.SolidBrush ([Drawing.Color]::FromArgb(170,180,190)); $dk=New-Object Drawing.SolidBrush ([Drawing.Color]::FromArgb(40,46,54))
$g.DrawString('Distance model (LOD1) next to the game''s own',$fT,$wh,14,8)
$x=0; foreach($t in 'Full model','Distance model, front','Distance model, rear'){ $g.DrawString($t,$fL,$gr,$x+14,58); $x+=$cw }; $g.DrawString('Actual size at the swap (1080p)',$fL,$gr,$x+14,58)
$y=$top; foreach($r in $rows){ $n=$r[0]; $g.DrawString($r[1],$fL,$wh,14,$y+6); $g.DrawString($r[2],$fS,$gr,$cw+14,$y+8)
 $i=0; foreach($f in "lod0_f","lod1_f","lod1_r"){ $im=[Drawing.Image]::FromFile("$W\fpt\lod_${n}_$f.png"); $g.DrawImage($im,$i*$cw+4,$y+38,$cw-8,$ch-4); $im.Dispose(); $i++ }
 $k=0; foreach($f in "lod0","lod1"){ $im=[Drawing.Image]::FromFile("$W\fpt\lod_${n}_${f}_far.png"); $g.DrawImageUnscaled($im,$cw*3+90,$y+58+$k*160); $im.Dispose(); $g.DrawString($(if($k){'distance'}else{'full'}),$fS,$dk,$cw*3+90,$y+168+$k*160); $k++ }
 $g.DrawString('swaps at about '+$r[3],$fS,$gr,$cw*3+14,$y+8); $y+=$rh }
$g.Dispose(); $b.Save("$W\lod_compare.png"); $b.Dispose(); 'ok'
