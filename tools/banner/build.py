"""Build the self-contained README image. Run with Python, Pillow, NumPy and requests."""
import base64
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import math
import random
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageOps
from art import source, still
import scenes
from terrain import paint_ground

ROOT = Path(__file__).resolve().parents[2]
SIZE = (896, 336)
VIEWBOX = "0 0 896 336"
ORDER = ["village", *scenes.WORLDS]
RESAMPLE = Image.Resampling.LANCZOS


def encode(image, lossless=False):
    buffer = BytesIO()
    image.save(buffer, "WEBP", quality=87, method=6, lossless=lossless)
    return "data:image/webp;base64," + base64.b64encode(buffer.getvalue()).decode()


def image_tag(image, x=0, y=0):
    return f'<image x="{x}" y="{y}" width="{image.width}" height="{image.height}" href="{encode(image)}"/>'


def resize(image, height):
    return image.resize((max(1,round(image.width*height/image.height)),round(height)),RESAMPLE)


def strip(frames, width, height, duration):
    film = Image.new("RGBA",(width*len(frames),height))
    for i,frame in enumerate(frames):
        film.paste(frame,(i*width,0))
    return (f'<svg width="{width}" height="{height}" overflow="hidden"><g class="film" '
            f'style="--travel:-{film.width}px;--period:{duration}s;--frames:{len(frames)}">'
            f'{image_tag(film)}</g></svg>')


def tint_frame(image, tint):
    if not tint:
        return image
    color, amount = tint
    layer = Image.new("RGBA", image.size, color)
    layer.putalpha(image.getchannel("A"))
    return Image.blend(image, layer, amount)


@lru_cache(maxsize=None)
def actor_art(key,height,tint=None):
    with Image.open(source(key)) as original:
        count = getattr(original,"n_frames",1)
        if count == 1:
            im = tint_frame(resize(still(key),height), tint)
            return image_tag(im), im.width
        frames = []
        duration = 0
        target_frames = 14 if key == "panda" else 12
        cap = min(target_frames, count)
        indices = set(round(i*count/cap) for i in range(cap))
        bounds = Image.new("L", original.size)
        for i in range(count):
            original.seek(i)
            duration += original.info.get("duration",100)
            if i in indices:
                frame = original.convert("RGBA")
                bounds.paste(255, mask=frame.getchannel("A"))
                frames.append(frame)
        bbox = bounds.getbbox()
        frames = [tint_frame(resize(im.crop(bbox),height), tint) for im in frames]
        cycle = max(.65, duration/1000)
        return strip(frames,frames[0].width,height,cycle), frames[0].width


class Stage:
    def __init__(self,key):
        self.key = key
        _,palette = scenes.WORLDS[key]
        colors = [ImageColor.getrgb(color) for color in palette]
        y,x = np.mgrid[0:336,0:896]
        axis = np.clip(y/260 + .10*np.exp(-((x-580)/335)**2),0,1)
        rgb = np.stack([np.interp(axis,[0,.7,1],[c[i] for c in colors]) for i in range(3)],axis=-1)
        self.base = Image.fromarray(rgb.astype("uint8")).convert("RGBA")
        self.fog = palette[1]
        self.rand = random.Random(key)
        self.layers = []
        self.definitions = {}
        self.thumb_overlays = []
        self.liquid = []
        if key == "ocean":
            d = ImageDraw.Draw(self.base)
            for layer in range(2):
                col = tuple(round(c*(.80-.13*layer)) for c in colors[1])
                for px in range(0,896,8):
                    skyline = 182+13*layer+13*math.sin(px/91+layer)+6*math.cos(px/45-layer)
                    d.rectangle((px,round(skyline),px+7,336),fill=col)

    def plate(self,image):
        self.base = image.convert("RGBA")

    def floating(self,image,x,y,h,motion="hover",dx=0,dy=-4,period=9):
        im = resize(image.convert("RGBA"),h)
        self.thumb_overlays.append((im, (round(x-im.width/2), round(y-h))))
        delay=-period*(len(self.layers)%4)/6
        self.layers.append(
            f'<g transform="translate({x} {y})" style="--dx:{dx}px;--dy:{dy}px;--time:{period}s;--phase:{delay:.2f}s">'
            f'<g class="motion-{motion}">'
            f'{image_tag(im,-im.width/2,-h)}</g></g>')

    def place(self,key,x,y,h,mist=0):
        im = resize(still(key),h)
        if mist:
            tint = Image.new("RGBA",im.size,self.fog)
            tint.putalpha(im.getchannel("A"))
            im = Image.blend(im,tint,mist)
        pos = (round(x-im.width/2),round(y-h))
        self.base.alpha_composite(im,pos)
        for frame in self.liquid:
            frame.paste((0,0,0,0),pos,im)

    def panorama(self,key,opacity):
        backdrop=ImageOps.fit(still(key).convert("RGB"),SIZE,method=RESAMPLE,centering=(.5,.38))
        self.base=Image.blend(self.base,backdrop.convert("RGBA"),opacity)

    def ground(self):
        paint_ground(self)
        if self.key == "ocean":
            # A water column absorbs contrast across the seabed.
            self.base = Image.blend(self.base, Image.new("RGBA",SIZE,"#1c778d"),.29)

    def moon(self,x,y,size):
        with Image.open(source("moon_phases")) as atlas:
            tile = atlas.convert("RGB").crop((0,0,32,32))
            # Vanilla moon atlases use additive blending against the night sky.
            lum = ImageOps.grayscale(tile)
            im = Image.new("RGBA",tile.size,"#f7dfb6")
            im.putalpha(lum.point(lambda value: 0 if value<40 else min(255,value*2)))
            self.base.alpha_composite(resize(im.crop(im.getbbox()),size),(x,y))

    def rays(self):
        layer = Image.new("RGBA",SIZE)
        draw = ImageDraw.Draw(layer)
        for x,w in [(130,22),(188,56),(487,28),(667,63),(756,18)]:
            draw.polygon([(x,0),(x+w,0),(x-58,246),(x-96,246)],fill=(170,244,223,18))
        mask=np.array(layer)
        mask[:,:,3]=(mask[:,:,3]*np.linspace(1,0,336)[:,None]).astype("uint8")
        self.base.alpha_composite(Image.fromarray(mask))

    def actor(self,key,x,y,h,motion,dx,dy,period,flip=False,tint=None,shadow=False,turn=None):
        art,w=actor_art(key,h,tint)
        tint_id = f"-{tint[0].strip('#')}-{round(tint[1]*100)}" if tint else ""
        ident=f"art-{key}-{h}{tint_id}"
        self.definitions[ident]=f'<g id="{ident}">{art}</g>'
        should_turn = (motion in ("walk","swim","fly")) if turn is None else turn
        # Match initial facing direction to travel direction for left-facing source art.
        auto_flip = flip or (should_turn and dx > 0)
        im = tint_frame(resize(still(key),h), tint)
        if auto_flip:
            im = ImageOps.mirror(im)
        if shadow:
            scale_x = 0.72
            sh_w = max(8, round(w * scale_x))
            sh_h = max(3, round(h * 0.11))
            sh = Image.new("RGBA", (sh_w, sh_h))
            ImageDraw.Draw(sh).ellipse((0, 0, sh_w-1, sh_h-1), fill=(0, 0, 0, 90))
            self.thumb_overlays.append((sh, (round(x - sh_w/2), round(y - sh_h*0.65))))
            sh_svg = f'<ellipse cx="0" cy="{-sh_h*0.15:.1f}" rx="{sh_w/2:.1f}" ry="{sh_h/2:.1f}" fill="#000" fill-opacity=".35"/>'
        else:
            sh_svg = ''
        self.thumb_overlays.append((im, (round(x-w/2), round(y-h))))
        turn_attr = ' class="turn-around"' if should_turn else ''
        mirror = ' transform="scale(-1 1)"' if auto_flip else ''
        delay=-period*(len(self.layers)%4)/6
        self.layers.append(
            f'<g transform="translate({x} {y})" style="--dx:{dx}px;--dy:{dy}px;--time:{period}s;--phase:{delay:.2f}s">'
            f'<g class="motion-{motion}">{sh_svg}<g{turn_attr}><g{mirror}><g transform="translate({-w/2} {-h})">'
            f'<use href="#{ident}"/></g></g></g></g></g>')

    def shulker(self,x,y,h):
        opened=resize(still("shulker"),h)
        closed=still("shell")
        closed=resize(closed,round(closed.height*opened.width/closed.width))
        self.thumb_overlays.append((closed, (round(x-closed.width/2), round(y-closed.height))))
        self.layers.append(f'<g transform="translate({x} {y})"><g class="shell-closed">'
                           +image_tag(closed,-closed.width/2,-closed.height)+'</g><g class="shell-open">'
                           +image_tag(opened,-opened.width/2,-opened.height)+'</g></g>')

    def lantern(self,x,y,h,sea=False):
        key="lantern" if sea else "soul-lantern"
        self.place(key,x,y,h)
        self.layers.append(f'<circle class="glimmer" cx="{x}" cy="{y-h/2}" r="{h*1.24}" fill="url(#lantern-light)"/>')

    def particles(self,kind,count):
        for i in range(count):
            x=self.rand.randrange(8,888)
            y=self.rand.randrange(18 if kind=="end" else 104,323)
            speed=self.rand.uniform(3.5,8)
            phase=self.rand.uniform(-8,0)
            size=self.rand.choice((1.2,1.7,2.4))
            if kind == "bubble":
                shape=f'<circle r="{size}" stroke="#baf0e8" stroke-width=".85" fill="none"/>'
            else:
                if kind=="nether-spore":
                    color="#ff6b8b" if x < 448 else "#46e6d4"
                else:
                    color={"spore":"#55ebdf","end":"#da8cf4","leaf":"#adc46e","ember":"#ffbe6c"}[kind]
                if kind=="ember" and i%3==0: color="#4e2832";size=3.5
                shape=f'<rect width="{size*1.45:.1f}" height="{size}" fill="{color}"/>'
            self.layers.append(f'<g transform="translate({x} {y})"><g class="particle" style="--time:{speed:.2f}s;'
                               f'--phase:{phase:.2f}s;--dy:{18 if kind=="leaf" else -27}px;--dx:{9 if i%2 else -7}px">'
                               f'{shape}</g></g>')

    def finish(self):
        elements=[image_tag(self.base.convert("RGB"))]
        if self.liquid:
            box=self.liquid[0].getbbox()
            frames=[im.crop(box) for im in self.liquid]
            elements.append(f'<g transform="translate({box[0]} {box[1]})">'+
                            strip(frames,frames[0].width,frames[0].height,2.4 if self.key=="nether" else 1.2)+'</g>')
        return ''.join(elements+self.layers)


def village_layers():
    original=(ROOT/"assets/village-banner.svg").read_text(encoding="utf-8")
    root=ET.fromstring(original)
    shadow,face=root[-2:]
    assert root.attrib["viewBox"]==VIEWBOX
    assert [g.attrib["transform"] for g in (shadow,face)]==["translate(256 137)","translate(256 132)"]
    assert shadow.attrib["fill"]=="#101624" and face.attrib["fill"]=="#fff4d6"
    # Keep the source markup verbatim, including the original glyph paths.
    head,scenery=original[original.index("<defs>"):].split("</style>",1)
    start=scenery.index('<g fill="'+shadow.attrib['fill']+'"')
    return head+"</style>",scenery[:start],scenery[start:scenery.rindex("</svg>")]


def playback_css():
    # The next scene dissolves over its still-opaque predecessor. At the wrap,
    # Ocean dissolves out to reveal the original village underneath.
    css=['.world{display:none} #world-village{display:inline}']
    for i,key in enumerate(ORDER[1:],1):
        start=i*100/7
        end=(i+1)*100/7
        fade=.95
        stops=f'0%,{start:.4f}%{{opacity:0;visibility:hidden}}{start+.001:.4f}%{{opacity:0;visibility:visible}}'
        stops+=f'{start+fade:.4f}%{{opacity:1}}'
        if i==6:
            stops+='99.05%{opacity:1}100%{opacity:0;visibility:visible}'
        else:
            stops+=f'{end+fade:.4f}%{{opacity:1;visibility:visible}}{end+fade+.001:.4f}%,100%{{opacity:0;visibility:hidden}}'
        css.append(f'@keyframes show-{key}{{{stops}}} #world-{key}{{display:inline;animation:show-{key} 56s linear infinite}}')
    css.append('@media(prefers-reduced-motion:reduce){.world[id]:not(#world-village){display:none;animation:none}}')
    css.append('.select:target ~ .world,.select:target ~ #name{display:none!important;animation:none!important}')
    for key in ORDER:
        css.append(f'#{key}:target ~ #world-{key},#still-{key}:target ~ #world-{key}{{display:inline!important;visibility:visible;opacity:1;animation:none!important}}')
    css.append('#rest:target ~ #world-village,#rest:target ~ #name,#lettering:target ~ #name{display:inline!important}')
    css.append('svg:has(.still:target) *{animation:none!important}svg:has(.still:target) .shell-open{opacity:0}svg:has(.still:target) .particle{opacity:.4}')
    return '\n'.join(css)


def main():
    head,village,name=village_layers()
    groups=[f'<g class="world" id="world-village">{village}</g>']
    defs={}
    for key in scenes.WORLDS:
        stage=Stage(key)
        getattr(scenes,key)(stage)
        preview = stage.base.copy().convert("RGBA")
        for im, pos in stage.thumb_overlays:
            preview.alpha_composite(im, pos)
        thumb = preview.crop((0,56,896,336)).convert("RGB").resize((256,80),RESAMPLE)
        thumbs = ROOT/"gallery"/"thumbs"
        thumbs.mkdir(exist_ok=True)
        thumb.save(thumbs/(key+".webp"),quality=83)
        groups.append(f'<g class="world" id="world-{key}">{stage.finish()}</g>')
        defs.update(stage.definitions)
    sheet=(Path(__file__).with_name("motion.css")).read_text(encoding="utf-8-sig").lstrip("\ufeff")
    selectors=''.join(f'<g id="{key}" class="select"/>' for key in [*ORDER,"lettering"])
    selectors+=''.join(f'<g id="still-{key}" class="select still"/>' for key in ORDER)+'<g id="rest" class="select still"/>'
    light='<radialGradient id="lantern-light"><stop stop-color="#9bfff0" stop-opacity=".65"/><stop offset="1" stop-color="#64eaff" stop-opacity="0"/></radialGradient>'
    output=(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{VIEWBOX}" role="img" aria-labelledby="gallery-title">'
            '<title id="gallery-title">Gowtham J — seven Minecraft worlds</title>'
            '<desc>Village, jungle, Nether fortress, End city, ancient city, Nether forest and ocean monument.</desc>'
            +head+'<style>'+sheet+playback_css()+'</style><defs>'+light+''.join(defs.values())+'</defs>'
            +selectors+''.join(groups)+'<g id="name">'+name+'</g></svg>\n')
    (ROOT/"assets/worlds.svg").write_text(output,encoding="utf-8",newline="\n")


if __name__=="__main__":
    main()
