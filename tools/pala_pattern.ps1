# Flat sample of the PALA tail pattern: the tile, and three triangle sizes laid on the fin's true side outline (kshape.fin_points). Nothing here touches the livery.
Add-Type -AssemblyName System.Drawing
$out = Join-Path $PSScriptRoot '..\work\armed\pala_tail_pattern.png'
$K = 2; $W = 2000 * $K; $H = 1160 * $K
$bmp = New-Object System.Drawing.Bitmap $W, $H; $g = [System.Drawing.Graphics]::FromImage($bmp); $g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAliasGridFit'
$g.Clear([System.Drawing.Color]::FromArgb(150, 158, 166))
$red = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(0x90, 0, 0)); $white = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(0xe6, 0xe6, 0xe6))
$ink = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(24, 26, 28)); $pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(24, 26, 28)), (5 * $K)
$big = New-Object System.Drawing.Font 'Bahnschrift SemiBold Condensed', (34 * $K), ([System.Drawing.FontStyle]::Regular), ([System.Drawing.GraphicsUnit]::Pixel)
$small = New-Object System.Drawing.Font 'Bahnschrift SemiBold Condensed', (24 * $K), ([System.Drawing.FontStyle]::Regular), ([System.Drawing.GraphicsUnit]::Pixel)
function Add-Tiles($path, [double]$a, [double]$x0, [double]$y0, [double]$x1, [double]$y1, [double]$ox, [double]$oy) {
  # red ground, white triangles pointing up, each row shifted half a triangle: the tiling in the middle of the PALA roundel
  $g.SetClip($path); $g.FillRectangle($red, [single]$x0, [single]$y0, [single]($x1 - $x0), [single]($y1 - $y0)); $h = $a * [Math]::Sqrt(3) / 2
  $r0 = [int][Math]::Floor(($y0 - $oy) / $h) - 1; $r1 = [int][Math]::Ceiling(($y1 - $oy) / $h) + 1
  for ($r = $r0; $r -le $r1; $r++) {
    $yb = $oy + $r * $h; $sh = 0.5 * $a * ([Math]::Abs($r) % 2); $c0 = [int][Math]::Floor(($x0 - $ox) / $a) - 2; $c1 = [int][Math]::Ceiling(($x1 - $ox) / $a) + 2
    for ($c = $c0; $c -le $c1; $c++) { $x = $ox + $c * $a + $sh
      $p = [System.Drawing.PointF[]]@((New-Object System.Drawing.PointF ([single]$x), ([single]$yb)), (New-Object System.Drawing.PointF ([single]($x + $a)), ([single]$yb)), (New-Object System.Drawing.PointF ([single]($x + $a / 2)), ([single]($yb - $h))))
      $g.FillPolygon($white, $p) } }
  $g.ResetClip(); $g.DrawPath($pen, $path) }
# the tile
$path = New-Object System.Drawing.Drawing2D.GraphicsPath; $path.AddRectangle((New-Object System.Drawing.RectangleF ([single](60 * $K)), ([single](130 * $K)), ([single](480 * $K)), ([single](480 * $K))))
Add-Tiles $path (120 * $K) (60 * $K) (130 * $K) (540 * $K) (610 * $K) (60 * $K) (130 * $K); $g.DrawString('THE PATTERN', $big, $ink, [single](54 * $K), [single](70 * $K))
# the fin, three sizes; right side seen, nose to the right
$fin = @(@(-6.86, 3.04), @(-6.13, 1.85), @(-6.60, 0.99), @(-6.94, 1.02), @(-6.69, 1.85), @(-7.17, 3.05)); $S = 440 * $K; $n = 0
foreach ($o in @(@('A', 0.10), @('B', 0.155), @('C', 0.24))) {
  $left = (600 + 455 * $n) * $K; $fx = { param($y) $left + ($y + 7.17) * $S }; $fy = { param($h) (1075 * $K) - ($h - 0.99) * $S }
  $path = New-Object System.Drawing.Drawing2D.GraphicsPath; $pts = [System.Drawing.PointF[]]($fin | ForEach-Object { New-Object System.Drawing.PointF ([single](& $fx $_[0])), ([single](& $fy $_[1])) }); $path.AddPolygon($pts)
  Add-Tiles $path ($o[1] * $S) $left (& $fy 3.10) ($left + 1.1 * $S) (& $fy 0.95) (& $fx (-6.41)) (& $fy 1.85)
  $g.DrawString($o[0], $big, $ink, [single]$left, [single](70 * $K)); $g.DrawString(('{0:0.#} cm triangles' -f ($o[1] * 100)), $small, $ink, [single]($left + 34 * $K), [single](79 * $K)); $n++ }
$g.Dispose(); $o2 = New-Object System.Drawing.Bitmap ($W / $K), ($H / $K); $g2 = [System.Drawing.Graphics]::FromImage($o2); $g2.InterpolationMode = 'HighQualityBicubic'; $g2.PixelOffsetMode = 'HighQuality'
$g2.DrawImage($bmp, 0, 0, [int]($W / $K), [int]($H / $K)); $o2.Save($out); $g2.Dispose(); $bmp.Dispose(); $o2.Dispose(); 'saved'
