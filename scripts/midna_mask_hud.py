"""Prepare and encode the mask portrait while keeping the stock HUD layout."""
from io import BytesIO
from PIL import Image, ImageFilter, ImageEnhance
import pipeline as p
from wwlib.bti import BTIFile

OUT=p.ROOT/'work/midna-mask'
MEMBER='main2d/timg/midona64.bti'
OVERLAY='overlay/res/Layout/main2D/'+MEMBER

def build_icon():
    p.run([p.BLENDER,'-b','--factory-startup','--python-exit-code','1','--python',
           p.ROOT/'scripts/render_midna_mask_icon.py','--',p.ROOT],'midna-hud-render.log')
    icon=Image.open(OUT/'hud-render.png').convert('RGBA')
    alpha=icon.getchannel('A')
    # Native portrait has a charcoal edge and a narrow weathered ivory rim.
    canvas=Image.new('RGBA',icon.size)
    for radius,color in [(31,(25,23,20)),(27,(164,153,122)),(17,(30,25,25))]:
        layer=Image.new('RGBA',icon.size,color+(0,))
        layer.putalpha(alpha.filter(ImageFilter.MaxFilter(radius)))
        canvas=Image.alpha_composite(canvas,layer)
    rgb=ImageEnhance.Brightness(ImageEnhance.Color(icon).enhance(.80)).enhance(1.12)
    mask=Image.alpha_composite(canvas,rgb).resize((50,50),Image.Resampling.LANCZOS)
    dump=OUT/'dump/files/res/Layout/main2D.arc'
    arc=p.RARC();arc.read(BytesIO(dump.read_bytes()))
    original=dict(p.archive_files(arc))[MEMBER].data.getvalue()
    texture=BTIFile(BytesIO(original))
    assert (texture.width,texture.height)==(64,64)
    # Keep Midna's original portrait and lay the smaller mask over her face.
    canvas=texture.render().convert('RGBA')
    original_pixels=canvas.copy()
    canvas.alpha_composite(mask,(7,14))
    assert canvas.crop((0,0,64,14)).tobytes()==original_pixels.crop((0,0,64,14)).tobytes()
    canvas.save(OUT/'hud-icon.png')
    texture.replace_image(canvas)
    texture.save_changes()
    data=texture.data.getvalue()
    decoded=BTIFile(BytesIO(data))
    assert (decoded.width,decoded.height)==(64,64)
    assert decoded.image_format==BTIFile(BytesIO(original)).image_format
    pixels=decoded.render().convert('RGBA')
    pixels.save(p.ROOT/'reports/midna-mask-hud-icon.png')
    assert pixels.getpixel((0,0))[3]==0
    # A contrasting backdrop makes outline/alpha problems visible at native size.
    preview=Image.new('RGBA',(192,64),(75,83,67,255))
    preview.alpha_composite(BTIFile(BytesIO(original)).render().convert('RGBA'),(16,0))
    preview.alpha_composite(pixels,(112,0))
    preview.resize((768,256),Image.Resampling.NEAREST).save(p.ROOT/'reports/midna-mask-hud-comparison.png')
    return data,{'member':MEMBER,'original_sha256':p.sha(original),'sha256':p.sha(data),
                 'dimensions':[64,64],'format':decoded.image_format.name,
                 'mask_size':[50,50],'mask_position':[7,14],
                 'generated_from':'smaller model render composited over the original Midna portrait'}
