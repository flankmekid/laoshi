# Run from the repository root with PowerShell 7 on Windows.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$inbox = (Resolve-Path 'art-inbox/v2.4').Path
$stage = [IO.Directory]::CreateDirectory("$inbox/masters").FullName
function Export-Frame($source,$name,$w,$h,$x=0,$y=0,$width=$source.Width,$height=$source.Height) {
    $canvas = [Drawing.Bitmap]::new($w,$h)
    $g = [Drawing.Graphics]::FromImage($canvas)
    try {
        $g.InterpolationMode = 'HighQualityBicubic'
        $g.PixelOffsetMode = 'Half'
        $g.DrawImage($source,[Drawing.Rectangle]::new(0,0,$w,$h),$x,$y,$width,$height,[Drawing.GraphicsUnit]::Pixel)
        $canvas.Save("$stage/$name.png",[Drawing.Imaging.ImageFormat]::Png)
    } finally { $g.Dispose(); $canvas.Dispose() }
}
function Read-Art($pattern) {
    $files = @(Get-ChildItem -LiteralPath $inbox -Filter $pattern -File)
    if ($files.Count -ne 1) { throw "Expected one $pattern" }
    return [Drawing.Bitmap]::FromFile($files[0].FullName)
}
foreach ($who in 'lin_haoran','xu_ning') {
    $lin = $who -eq 'lin_haoran'
    $a = Read-Art $(if ($lin) {'*246800.png'} else {'*121053.png'})
    $b = Read-Art $(if ($lin) {'*b19473.png'} else {'*531dee.png'})
    $faces = 'neutral','delighted','amused','surprised','concerned','annoyed'
    try {
        for ($i=0; $i -lt 6; $i++) {
            $sheet = if ($i -lt 3) {$a} else {$b}
            if ($sheet.Width*4 -ne $sheet.Height*9) { throw 'Unexpected sheet dimensions' }
            $cell = $sheet.Width/3
            Export-Frame $sheet "$who-$($faces[$i])" 768 1024 (($i%3)*$cell) 0 $cell $sheet.Height
        }
        Export-Frame $a "$who-contact" 256 256 152 12 464 464
    } finally { $a.Dispose(); $b.Dispose() }
    $photo = Read-Art $(if ($lin) {'*c452e5.jpeg'} else {'gate2.jpeg'})
    Export-Frame $photo "$who-photo" 810 ([int](810*$photo.Height/$photo.Width))
    $photo.Dispose()
}
$map = Read-Art 'map.jpeg'
foreach ($w in 1024,2048) { Export-Frame $map "map-$w" $w ($w*9/16) }
$map.Dispose()
foreach ($orientation in 'v','p') {
    $wide = $orientation -eq 'v'
    $gate = Read-Art $(if ($wide) {'*2ef376.jpeg'} else {"'.jpeg"})
    foreach ($tier in 'desktop','mobile') {
        $w = if ($wide) {1920} else {1080}
        $h = if ($wide) {1080} else {1920}
        if ($tier -eq 'mobile') { $w/=2; $h/=2 }
        Export-Frame $gate "wide-$orientation-$tier" $w $h
        $x = if ($wide) {512} else {355}
        $y = if ($wide) {270} else {465}
        Export-Frame $gate "close-$orientation-$tier" $w $h $x $y ($gate.Width*5/7) ($gate.Height*5/7)
    }
    $gate.Dispose()
}
# Serialize the finished masters using the same WebP writer as the Blender pack.
@"
import sys, json
sys.path.insert(0, 'art/production')
import finish
from pathlib import Path
masters = Path('art-inbox/v2.4/masters')
pack = {}
for src in sorted(masters.glob('*.png')):
    with finish.Image.open(src) as img:
        pack[src.stem] = finish.webp(img, finish.RUNTIME / 'painted' / src.stem)
(finish.RUNTIME / 'painted.json').write_text(json.dumps(pack, indent=2), encoding='utf8')
"@ | python -
if ($LASTEXITCODE) { throw 'WebP export failed' }
