# Renders the stencil text sheet used by kpaint.py: white text on black, one label per row, plus an index file.
Add-Type -AssemblyName System.Drawing
$out = Join-Path $PSScriptRoot '..\ref\tex'; New-Item -ItemType Directory -Force $out | Out-Null
$L = [ordered]@{
 big='427'; year='90'; serial='90-0427'; danger='DANGER'; nostep='NO STEP'; bat_acc='BATTERY ACCESS'; bat_vent='BATTERY VENT'
 exit="EXIT RELEASE"; turnpull="TURN`nPULL"; ground='GROUND HERE'; fuel="FUEL  JP-8  NATO F-34"; hot='HOT EXHAUST'
 trans="TRANSMISSION OIL LEVEL ACCESS`nCLOSE AND LATCH BEFORE FLIGHT"; hyd='HYD FLUID MIL-H-83282'; lift='JACK POINT'
 rescue='RESCUE'; oil='ENGINE OIL MIL-L-23699'; nopush='NO PUSH'; shore='EXTERNAL POWER 28V DC'; tie='TIE DOWN'
 flare="FLARE`nONLY"; army='BOSCALI ARMY'; keepaway="DANGER`nKEEP AWAY"; navy='NAVY'; palaaf='PALAAF'; pala='PALA' }
$rowH = 128; $w = 2048; $bmp = New-Object System.Drawing.Bitmap $w, ($rowH * $L.Count); $g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.Color]::Black); $g.TextRenderingHint = 'AntiAliasGridFit'; $g.SmoothingMode = 'AntiAlias'; $i = 0; $idx = @()
foreach ($k in $L.Keys) {
  $t = $L[$k]; $lines = $t.Split("`n").Count; $path = New-Object System.Drawing.Drawing2D.GraphicsPath ([System.Drawing.Drawing2D.FillMode]::Winding)
  $fam = New-Object System.Drawing.FontFamily 'Bahnschrift SemiBold Condensed'
  $sf = New-Object System.Drawing.StringFormat ([System.Drawing.StringFormat]::GenericTypographic); if ($k -eq 'keepaway') { $sf.Alignment = 'Center' }
  $path.AddString($t, $fam, 0, 100, (New-Object System.Drawing.PointF 0, 0), $sf)
  $b = $path.GetBounds(); $s = [Math]::Min(116 / $b.Height, 2030 / $b.Width)
  $m = New-Object System.Drawing.Drawing2D.Matrix; $m.Scale($s, $s); $m.Translate(-$b.X, -$b.Y); $path.Transform($m)
  $m2 = New-Object System.Drawing.Drawing2D.Matrix; $m2.Translate(4, $i * $rowH + 6); $path.Transform($m2)
  $g.FillPath([System.Drawing.Brushes]::White, $path)
  $idx += "$k $([int]($b.Width*$s+8)) $([int]($b.Height*$s+12)) $lines"; $i++ }
$bmp.Save((Join-Path $out 'stencils.png')); $idx | Set-Content (Join-Path $out 'stencils.txt') -Encoding ascii; $g.Dispose(); $bmp.Dispose(); $idx
