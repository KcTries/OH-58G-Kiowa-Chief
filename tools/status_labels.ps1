# draws the failure labels onto work/unity_status.png with the game font, to check they are clear of the drawing and inside the area
Add-Type -AssemblyName System.Drawing
$w='C:\Users\user\Desktop\KiowaMod\work\';$b=[System.Drawing.Bitmap]::new($w+'unity_status.png');$o=[System.Drawing.Bitmap]::new($b);$b.Dispose();$g=[System.Drawing.Graphics]::FromImage($o);$g.TextRenderingHint='AntiAlias'
$pf=[System.Drawing.Text.PrivateFontCollection]::new();$ft=Get-ChildItem 'C:\Users\user\Desktop\NuclearOptionAssetRipperOutput_035\AssetRipper_export_0351\ExportedProject\Assets\Font' | ? {$_.Name -like 'regular_cozy*.?tf'} | select -First 1;$pf.AddFontFile($ft.FullName)
$sf=[System.Drawing.StringFormat]::new([System.Drawing.StringFormat]::GenericTypographic);$sf.Alignment='Center';$sf.LineAlignment='Center'
foreach($l in Get-Content ($w+'unity_status.txt')){$p=$l.Split('|');$f=[System.Drawing.Font]::new($pf.Families[0],[single]([double]$p[3]*4),[System.Drawing.FontStyle]::Regular,[System.Drawing.GraphicsUnit]::Pixel);$t=$p[4].Replace('/',"`n");$s=$g.MeasureString($t,$f,[System.Drawing.PointF]::Empty,$sf)
 $g.DrawString($t,$f,[System.Drawing.Brushes]::Red,[single](2000+[double]$p[0]*4),[single](600-[double]$p[1]*4),$sf);"{0}: x {1:n0}..{2:n0} y {3:n0}..{4:n0} units" -f $p[4],([double]$p[0]-$s.Width/8),([double]$p[0]+$s.Width/8),([double]$p[1]-$s.Height/8),([double]$p[1]+$s.Height/8)}
$o.Save($w+'unity_status_l.png')
