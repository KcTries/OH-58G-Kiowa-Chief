Add-Type -AssemblyName System.Drawing; $T='C:\Users\user\Desktop\KiowaMod\work\texprev'
$L=@(@('sg_a','Straight ahead'),@('sg_b','55 deg right'),@('sg_c','30 deg right, 30 deg down (limit)'),@('sg_d','20 deg right, 30 deg up (limit)'),@('sg_e','120 deg left, 15 deg down'),@('sg_out','On the aircraft: 35 deg left, 20 deg down'))
$b=New-Object Drawing.Bitmap 1920,1140; $g=[Drawing.Graphics]::FromImage($b); $g.Clear([Drawing.Color]::FromArgb(24,27,31)); $g.TextRenderingHint='AntiAliasGridFit'; $f=New-Object Drawing.Font 'Segoe UI Semibold',16
$i=0; foreach($q in $L){ $x=($i%3)*640; $y=[int][math]::Floor($i/3)*570; $im=[Drawing.Image]::FromFile("$T\prev_$($q[0]).png"); $g.DrawImage($im,$x+3,$y+42,634,520); $im.Dispose(); $g.DrawString($q[1].Replace(' deg',[string][char]176),$f,[Drawing.Brushes]::White,$x+10,$y+7); $i++ }
$g.Dispose(); $b.Save('C:\Users\user\Desktop\KiowaMod\work\sight_poses.png'); 'ok'
