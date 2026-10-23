"""Scene 1 sheets sliced in memory with stable feet and hull anchors."""
import arcade
import numpy as np
from PIL import Image, ImageOps
from game.app.constants import CHARACTERS_DIR, ASSETS_DIR
_TEXTURES = {}
_WATER_TEXTURES = {}
_FALL_TEXTURES = {}


def get_waterfall_textures():
    """Extract bright flowing highlights; discard the sheet's coloured matte."""
    if _FALL_TEXTURES:
        return _FALL_TEXTURES
    with Image.open(ASSETS_DIR / 'effects' / 'waterfall-sheet.png') as source:
        sheet = source.convert('RGBA')
    # The generated tall-water row is taller than the foam rows.
    rows = ((0, 220), (220, 580), (580, 780), (780, 1024))
    for name, (top, bottom), size in zip(
            ('small_flow', 'large_flow', 'small_foam', 'large_foam'), rows,
            ((48, 72), (78, 198), (72, 24), (110, 40))):
        images = []
        for col in range(6):
            cut = sheet.crop((round(col * sheet.width / 6), top,
                              round((col + 1) * sheet.width / 6), bottom))
            pixels = np.array(cut)
            rgb = pixels[:, :, :3].astype(float)
            brightness = rgb.mean(axis=2)
            keep = ((rgb[:, :, 1] > 190) & (rgb[:, :, 2] > 205)) | (brightness > 205)
            pixels[:, :, 3] = np.where(keep, np.clip((brightness - 160) * 3, 0, 220), 0).astype('uint8')
            images.append(Image.fromarray(pixels))
        bounds = [im.getchannel('A').getbbox() for im in images]
        box = (min(b[0] for b in bounds), min(b[1] for b in bounds),
               max(b[2] for b in bounds), max(b[3] for b in bounds))
        frames = [im.crop(box).resize(size, Image.Resampling.NEAREST) for im in images]
        if name.endswith('flow'):
            frames = [ImageOps.mirror(im) for im in frames]
        _FALL_TEXTURES[name] = [arcade.Texture(im) for im in frames]
    return _FALL_TEXTURES


def get_boat_water_textures():
    """Six-frame water clips, with consistent canvases and mirrored sailing."""
    if _WATER_TEXTURES:
        return _WATER_TEXTURES
    with Image.open(ASSETS_DIR / 'effects' / 'boat-water-sheet.png') as source:
        sheet = source.convert('RGBA')
    for row, name in enumerate(('bow', 'wake', 'dock')):
        frames = []
        for col in range(6):
            cut = sheet.crop((round(col * sheet.width / 6), round(row * sheet.height / 3),
                              round((col + 1) * sheet.width / 6), round((row + 1) * sheet.height / 3)))
            frames.append(arcade.Texture(cut.resize((144, 144), Image.Resampling.NEAREST)))
        _WATER_TEXTURES[name + '_west'] = frames
        _WATER_TEXTURES[name + '_east'] = [arcade.Texture(ImageOps.mirror(t.image)) for t in frames]
    return _WATER_TEXTURES

def get_delivery_textures():
    if _TEXTURES:
        return _TEXTURES
    folder = CHARACTERS_DIR / 'postman'
    with Image.open(folder / 'postman-sheet.png') as source:
        sheet = source.convert('RGBA')
    columns = (0, 440, 670, 900, 1312)
    rows = ((0,235), (235,475), (475,700), (700,935), (935,1199))
    people = []
    for top, bottom in rows:
        frames = []
        for col in range(4):
            cut = sheet.crop((columns[col],top,columns[col+1],bottom))
            # Ignore nearly invisible generation residue when measuring bounds.
            bounds = cut.getchannel('A').point(lambda a: 255 if a >= 64 else 0).getbbox()
            cut = cut.crop(bounds)
            cut = cut.resize((round(cut.width*.36),round(cut.height*.36)), Image.Resampling.NEAREST)
            canvas = Image.new('RGBA',(80,90))
            canvas.alpha_composite(cut,((80-cut.width)//2,90-cut.height))
            frames.append(arcade.Texture(canvas))
        people.append(frames)
    _TEXTURES.update(postman=people[0][0],down=people[0],up=people[1],left=people[2][:2],right=people[3],jump=people[4])
    with Image.open(folder / 'postman-boat-sheet.png') as source:
        sheet = source.convert('RGBA')
    # Hull bottoms exclude the changing paddle tips and standing sailor.
    for action, top, bottom, hull in (('row',0,397,349),('rise',397,710,686),('empty',710,1086,1015)):
        frames = []
        for col in range(4):
            cut = sheet.crop((col*362,top,(col+1)*362,bottom))
            canvas = Image.new('RGBA',(400,400))
            canvas.alpha_composite(cut,(19,350-(hull-top)))
            frames.append(arcade.Texture(canvas.resize((240,240),Image.Resampling.NEAREST)))
        _TEXTURES[action+'_west'] = frames
        _TEXTURES[action+'_east'] = [arcade.Texture(ImageOps.mirror(t.image)) for t in frames]
    _TEXTURES['boat_west'] = _TEXTURES['row_west'][0]
    _TEXTURES['boat_east'] = _TEXTURES['row_east'][0]
    return _TEXTURES
