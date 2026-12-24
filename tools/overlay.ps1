param([string]$work = "C:\Users\user\Desktop\KiowaMod\work")
# Composite the stage renders (blue, semi-transparent) over the 3-view reference and cut out zoomed views.
Add-Type -AssemblyName System.Drawing
$ref = [Drawing.Bitmap]::FromFile("C:\Users\user\Desktop\KiowaMod\ref\images\3view.png")
$out = New-Object Drawing.Bitmap $ref.Width, $ref.Height
$g = [Drawing.Graphics]::FromImage($out)
$g.DrawImage($ref, 0, 0, $ref.Width, $ref.Height)
$cm = New-Object Drawing.Imaging.ColorMatrix
$cm.Matrix33 = 0.45
$ia = New-Object Drawing.Imaging.ImageAttributes
$ia.SetColorMatrix($cm)
foreach ($v in "side", "front", "top") {
  $r = [Drawing.Bitmap]::FromFile("$work\ov_$v.png")
  $g.DrawImage($r, (New-Object Drawing.Rectangle 0, 0, $r.Width, $r.Height), 0, 0, $r.Width, $r.Height, 'Pixel', $ia)
  $r.Dispose()
}
# redraw the reference lines on top so they stay visible
$ref.MakeTransparent([Drawing.Color]::White)
$g.DrawImage($ref, 0, 0, $ref.Width, $ref.Height)
$out.Save("$work\overlay_full.png")
function Crop($x, $y, $w, $h, $name, $s) {
  $b = New-Object Drawing.Bitmap ([int]($w*$s)), ([int]($h*$s)); $gg = [Drawing.Graphics]::FromImage($b)
  $gg.InterpolationMode = 'HighQualityBicubic'
  $gg.DrawImage($out, (New-Object Drawing.Rectangle 0, 0, $b.Width, $b.Height), (New-Object Drawing.Rectangle $x, $y, $w, $h), 'Pixel')
  $b.Save("$work\$name.png"); $gg.Dispose(); $b.Dispose()
}
Crop 230 640 760 580 "ov_crop_sidefront" 1.3
Crop 850 780 700 400 "ov_crop_sidetail" 1.3
Crop 480 20 380 520 "ov_crop_front" 1.5
Crop 1760 90 360 1100 "ov_crop_top" 0.9
$g.Dispose(); $out.Dispose(); $ref.Dispose()
