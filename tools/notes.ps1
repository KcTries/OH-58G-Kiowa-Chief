# draws the numbered notes of karmed.py on a render: notes.ps1 -img x.png -title "..." -out y.png   (reads x.json; labels go to the nearer side, spaced so none overlap)
param([string]$img,[string]$title,[string]$out)
Add-Type -AssemblyName System.Drawing
$n=@(Get-Content ($img -replace '\.png$','.json') -Raw|ConvertFrom-Json|%{$_});$b=[Drawing.Image]::FromFile($img);$W=$b.Width;$H=$b.Height;$o=[Drawing.Bitmap]::new($W,$H)
$g=[Drawing.Graphics]::FromImage($o);$g.SmoothingMode='AntiAlias';$g.TextRenderingHint='AntiAliasGridFit';$g.DrawImage($b,0,0,$W,$H);$b.Dispose()
$f=[Drawing.Font]::new('Segoe UI Semibold',22,'Regular','Pixel');$ft=[Drawing.Font]::new('Segoe UI Semibold',32,'Regular','Pixel')
$bg=[Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(215,18,22,24));$wh=[Drawing.Brushes]::White;$am=[Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(255,196,64));$pen=[Drawing.Pen]::new([Drawing.Color]::FromArgb(255,196,64),2.5);$ph=[Drawing.Pen]::new([Drawing.Color]::FromArgb(150,0,0,0),5)
$ts=$g.MeasureString($title,$ft);$g.FillRectangle($bg,24,24,$ts.Width+28,$ts.Height+12);$g.DrawString($title,$ft,$wh,38,30)
$bh=42;$top=110
$mid=($n|%{$_.x}|Measure-Object -Average).Average;$n=@($n|Sort-Object x);$cut=[Math]::Floor($n.Count/2)
for($s=0;$s -lt 2;$s++){
  $set=@(if($s -eq 0){$n|Select-Object -First $cut}else{$n|Select-Object -Skip $cut});$set=@($set|Sort-Object y);$y=$top
  $pos=@(foreach($q in $set){$lw=$g.MeasureString($q.text,$f).Width+22;$ty=[Math]::Max($y,$q.y*$H-$bh/2);$y=$ty+$bh+14;[pscustomobject]@{q=$q;w=$lw;y=$ty}})
  $over=($y-14)-($H-24);if($over -gt 0){foreach($p in $pos){$p.y-=$over}}
  foreach($p in $pos){$x=if($s -eq 0){24}else{$W-24-$p.w};$px=$p.q.x*$W;$py=$p.q.y*$H;$ex=if($s -eq 0){$x+$p.w}else{$x};$ey=$p.y+$bh/2
    $g.DrawLine($ph,$ex,$ey,$px,$py);$g.DrawLine($pen,$ex,$ey,$px,$py);$g.FillEllipse($am,$px-6,$py-6,12,12)
    $g.FillRectangle($bg,$x,$p.y,$p.w,$bh);$g.DrawRectangle($pen,$x,$p.y,$p.w,$bh);$g.DrawString($p.q.text,$f,$wh,$x+10,$p.y+6)
    if($x -lt 0 -or $x+$p.w -gt $W -or $p.y -lt 80 -or $p.y+$bh -gt $H){"LABEL OUT OF PICTURE: $($p.q.text)"}}
}
$g.Dispose();$o.Save($out);$o.Dispose()
