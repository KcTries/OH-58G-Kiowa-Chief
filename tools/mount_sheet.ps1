param([string]$side='')   # 'L_' = left pylon
Add-Type -AssemblyName System.Drawing
$w='C:\Users\user\Desktop\KiowaMod\work\mounts\';$n=(Get-ChildItem $w -Filter '*_front.png' | where { $_.Name.StartsWith('L_') -eq ($side -eq 'L_') } | sort LastWriteTime).BaseName -replace '_front$','';$k=0.5
$o=[System.Drawing.Bitmap]::new(1350,[int](320*$n.Count));$g=[System.Drawing.Graphics]::FromImage($o);$g.InterpolationMode='HighQualityBicubic';$ft=[System.Drawing.Font]::new('Arial',14,[System.Drawing.FontStyle]::Bold);$j=0
foreach($m in $n){$i=0;foreach($v in 'front','side','close'){$b=[System.Drawing.Image]::FromFile($w+$m+"_$v.png");$g.DrawImage($b,$i*450,$j*320,450,320);$b.Dispose();$i++};$g.DrawString($m,$ft,[System.Drawing.Brushes]::Black,6,$j*320+4);$j++}
$o.Save('C:\Users\user\Desktop\KiowaMod\work\mounts_sheet'+$side+'.png')
