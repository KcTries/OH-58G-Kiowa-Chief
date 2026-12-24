# tile pictures: sheet.ps1 -out x.png -cols 2 -w 900 file file ...
param([string]$out,[int]$cols=2,[int]$w=900,[Parameter(ValueFromRemainingArguments=$true)][string[]]$f)
Add-Type -AssemblyName System.Drawing
$a=$f|%{[Drawing.Image]::FromFile($_)};$h=[int]($w*$a[0].Height/$a[0].Width);$rows=[Math]::Ceiling($a.Count/$cols)
$o=[Drawing.Bitmap]::new($w*$cols,$h*$rows);$g=[Drawing.Graphics]::FromImage($o);$g.InterpolationMode='HighQualityBicubic'
for($i=0;$i -lt $a.Count;$i++){$g.DrawImage($a[$i],($i%$cols)*$w,[Math]::Floor($i/$cols)*$h,$w,$h);$a[$i].Dispose()};$g.Dispose();$o.Save($out)
