# From the repository root. Preserve originals and previously imported scenes.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$root = 'art-inbox/v2.4/Gemini-Arrival'
$stage = [IO.Directory]::CreateDirectory((Join-Path $root 'exports')).FullName
foreach ($scene in 'airport','metro','printshop','passage') {
    $files = @(Get-ChildItem -LiteralPath $root -File | Where-Object {
        $_.BaseName -eq $scene -and $_.Extension -in '.jpeg','.jpg','.png','.webp'
    })
    if (!$files.Count) { continue }
    if ($files.Count -gt 1) { throw "Duplicate artwork for $scene" }
    if ($files[0].Extension -eq '.webp') {
        Copy-Item -LiteralPath $files[0].FullName -Destination "$stage/$scene-source.webp"
        continue
    }
    $src = [Drawing.Image]::FromFile($files[0].FullName)
    try {
        if ($src.Width -lt $src.Height) { throw "$scene must be landscape" }
        foreach ($w in 1920,960) {
            $frame = [Drawing.Bitmap]::new($w,[int]($w*$src.Height/$src.Width))
            $graphics = [Drawing.Graphics]::FromImage($frame)
            try {
                $graphics.InterpolationMode = 'HighQualityBicubic'
                $graphics.DrawImage($src,0,0,$w,$frame.Height)
                $frame.Save("$stage/$scene-$w.png",[Drawing.Imaging.ImageFormat]::Png)
            } finally { $graphics.Dispose(); $frame.Dispose() }
        }
    } finally { $src.Dispose() }
}
@'
from pathlib import Path
import json, sys, shutil
sys.path.insert(0, 'art/production')
import finish
root = Path('art-inbox/v2.4/Gemini-Arrival')
manifest = Path('web/src/lib/arrival-art.json')
data = json.loads(manifest.read_text()) if manifest.exists() else {}
for scene in ('airport','metro','printshop','passage'):
    source = next((p for p in root.iterdir() if p.is_file() and p.stem == scene and p.suffix.lower() in ('.jpeg','.jpg','.png','.webp')), None)
    if not source:
        continue
    data[scene] = {}
    for tier, width in [('desktop',1920),('mobile',960)]:
        path = root/'exports'/f'{scene}-{width}.png'
        with finish.Image.open(source if source.suffix.lower()=='.webp' else path) as img:
            output = finish.webp(img, finish.RUNTIME/'story'/'a01'/f'{scene}-{tier}', (width,round(width*img.height/img.width)))
        url = output['url']
        dest = Path('web/static')/url.lstrip('/')
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(finish.RUNTIME/url.removeprefix(finish.URL),dest)
        data[scene][tier] = url
        print(url)
manifest.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
'@ | python -
if ($LASTEXITCODE) { throw 'Arrival export failed' }
