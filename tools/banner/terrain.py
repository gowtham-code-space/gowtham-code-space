"""Project unmodified Java block texture frames onto a staggered isometric grid."""
from functools import lru_cache
from math import sin, cos
import numpy as np
from PIL import Image
from art import source

MATERIALS = {
    "grass": ("grass_block_top", "dirt"), "podzol": ("podzol_top", "dirt"),
    "rock": ("stone","stone"), "nether": ("netherrack","netherrack"),
    "basalt": ("blackstone","basalt_side"), "lava": ("lava_still","lava_still"),
    "water": ("water_still","water_flow"), "end": ("end_stone","end_stone"),
    "deep": ("deepslate","deepslate"), "sculk": ("sculk","deepslate"),
    "sand": ("sand","sand"), "gravel": ("gravel","gravel"), "reef": ("prismarine","prismarine"),
}


@lru_cache(maxsize=None)
def texture(key, phase):
    with Image.open(source(key)) as raw:
        raw = raw.convert("RGBA")
        size = raw.width
        offset = int(phase / 8 * (raw.height // size)) * size
        return np.array(raw.crop((0, offset, size, offset+size)).resize((16,16), Image.Resampling.NEAREST))[:,:,:3]


@lru_cache(maxsize=1024)
def tile(material, depth, phase=0):
    top_key, side_key = MATERIALS[material]
    top, side = texture(top_key,phase), texture(side_key,phase)
    y,x = np.mgrid[0:14+depth,0:28] + .5
    u, v = (x-14)/28+y/14, (14-x)/28+y/14
    cap = (u<1)&(v<1)&(u>=0)&(v>=0)
    edge = 14 - abs(x-14)/2
    faces = (y >= edge) & (y < edge+depth)
    a = top[(v*16).astype(int)%16,(u*16).astype(int)%16].astype(float)
    b = side[((y-edge)*16/14).astype(int)%16,(x*16/14).astype(int)%16].astype(float)
    if material == "grass":
        a *= [.40,.65,.25]
    if material == "water":
        a = a * [.17,.47,.58] + [10,48,50]
        b = b * [.23,.58,.73] + [11,48,55]
    if material in ("sand","gravel","reef"):
        a *= [.73,.87,.85]
        b *= [.63,.78,.78]
    if material == "lava":
        b *= [1,.92,.8]
    else:
        b *= np.where(x[:,:,None]<14,.76,.61)
    rgb = np.where(cap[:,:,None],a,b)
    return Image.fromarray(np.dstack([np.clip(rgb,0,255).astype("uint8"),(cap|faces).astype("uint8")*255]))


def surface(world,x,row):
    ridge = sin(x/95 + row/5) + cos(x/63-row/5)
    level = round(ridge*.85)*3
    if world == "jungle":
        channel = abs(x-(427+row*3+29*sin(row/4)))
        falls = 27 if row < 7 else 0
        if channel < 46+row*.9:
            return "water", falls-6, 43
        return "grass", falls+level+(8 if channel<88 else 3), 46
    if world == "nether":
        channel = abs(x-(466+60*sin(row/5)))
        if channel < 117+sin(x/70)*24:
            return "lava",-7,24
        return ("basalt" if ridge>1.22 else "nether"), level+6,38
    if world == "end":
        # Leave open void between the nearer end-stone islands.
        lobe = min(((x-160)/253)**2+((row-9)/8.5)**2,((x-766)/215)**2+((row-8)/7.8)**2)
        if lobe > 1: return None
        return "end",round((1-lobe)*2)*4, 15+int((1-lobe)*32)
    if world == "ancient":
        return ("deep" if abs(ridge)<.4 else "sculk"),level,34
    return ("reef" if ridge>1.35 else "gravel" if ridge<-1.25 else "sand"),level,39


def paint_ground(stage):
    wet = stage.key in ("jungle","nether")
    for row in range(24):
        for x in range(-28+(row%2)*14,930,28):
            surface_info = surface(stage.key,x,row)
            if not surface_info: continue
            material, level, depth = surface_info
            y = 205 + row*7 - level + round(4*sin(x/100))
            pos = (x-14,y)
            block = tile(material,depth)
            stage.base.alpha_composite(block,pos)
            if wet:
                for phase,frame in enumerate(stage.liquid):
                    if material in ("water","lava"):
                        frame.alpha_composite(tile(material,depth,phase),pos)
                    else:
                        frame.paste((0,0,0,0),pos,block)
