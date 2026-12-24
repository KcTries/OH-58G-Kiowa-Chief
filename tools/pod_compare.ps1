# side by side pictures of named mounts: pod_compare.ps1 -out file.png -names a,b
param([string]$out, [string[]]$names)
Add-Type -AssemblyName System.Drawing
$w='C:\Users\user\Desktop\KiowaMod\work\mounts\'; $o=[Drawing.Bitmap]::new(1800,427*$names.Count); $g=[Drawing.Graphics]::FromImage($o); $g.InterpolationMode='HighQualityBicubic'; $ft=[Drawing.Font]::new('Arial',18,[Drawing.FontStyle]::Bold); $j=0
foreach($m in $names){$i=0; foreach($v in 'front','side','close'){$b=[Drawing.Image]::FromFile($w+$m+"_$v.png"); $g.DrawImage($b,$i*600,$j*427,600,427); $b.Dispose(); $i++}; $g.DrawString($m,$ft,[Drawing.Brushes]::Black,8,$j*427+6); $j++}
$o.Save($out)
