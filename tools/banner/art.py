"""Download the exact source art into a build cache. Outputs need no network."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from urllib.parse import quote
import os
import requests
from PIL import Image
import parrot_art

CACHE = Path(os.getenv("BANNER_ART_CACHE", Path.home() / ".cache" / "gowtham-banner"))
WIKI = "https://minecraft.wiki"
PACK = "https://assets.mcasset.cloud/1.21.4/assets/minecraft/textures/"
FLYING_PARROTS = {
    "parrot": ("parrot_red_blue.png", "parrot_red_blue_fly.gif"),
    "blue-parrot": ("parrot_blue.png", "parrot_blue_fly.gif"),
}
RENDERS = {
    "grove": "Ground_view_bamboo_jungle.png", "river": "V1.8.0_panorama_2.png",
    "panda": "Panda_JE1_BE1.png",
    "baby-panda": "Baby_Panda_JE4_BE2.png",
    "parrot": "Red_Parrot_JE1_BE1.png",
    "blue-parrot": "Blue_Parrot_JE1_BE1.png",
    "fern": "Jungle_Large_Fern.png",
    "fortress": "Nether_Fortress_Vibrant_Visuals.png",
    "ghast": "Ghast_JE3_BE3.gif", "blaze": "Blaze_JE2.gif",
    "skeleton": "Wither_Skeleton_JE4_BE3.png",
    "end-city": "Small_End_city_ship.png", "enderman": "Enderman_JE3_BE1.png",
    "shulker": "Shulker_JE1_BE1.png", "shell": "Shulker_Closed.png",
    "cavern": "Ancient_City_Vibrant_Visuals_point_lights.png",
    "warden": "Warden_move.gif", "boundary": "NetherBoundary.png",
    "piglin": "Piglin_JE1.png",
    "baby-piglin": "Baby_Piglin_JE1.png",
    "piglin-crossbow": "Piglin_with_Crossbow_targeting_JE.png",
    "hoglin": "Hoglin_JE3.png",
    "strider": "Strider_JE2_BE2.gif",
    "reef": "Coral_Reef.png", "kelp": "Kelp_JE3_BE2.gif",
    "monument": "Ocean_Monument.png", "guardian": "Guardian_JE2_BE2.gif",
    "fish": "Clownfish.png", "butterfly": "Ornate_Butterfly.png",
    "coral": "Tube_Coral_JE1_BE1.png", "brain": "Brain_Coral_JE1_BE1.png",
    "lantern": "Sea_Lantern_JE1.gif",
}


@lru_cache(maxsize=None)
def source(key):
    if key in FLYING_PARROTS:
        tex_name, gif_name = FLYING_PARROTS[key]
        tex_dest = CACHE / tex_name
        gif_dest = CACHE / gif_name
        CACHE.mkdir(parents=True, exist_ok=True)
        if not tex_dest.exists():
            response = requests.get(PACK + "entity/parrot/" + tex_name, timeout=40)
            response.raise_for_status()
            Image.open(BytesIO(response.content)).verify()
            tex_dest.write_bytes(response.content)
        parrot_art.build_flying_parrot_gif(tex_dest, gif_dest)
        return gif_dest
    filename = RENDERS.get(key, key + ".png")
    dest = CACHE / filename
    if not dest.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        if key in RENDERS:
            urls = [WIKI + "/images/" + quote(filename), WIKI + "/w/Special:FilePath/" + quote(filename)]
        else:
            urls = [PACK + "block/" + filename]
        for url in urls:
            try:
                response = requests.get(url, timeout=40)
                response.raise_for_status()
                Image.open(BytesIO(response.content)).verify()
                temp = dest.with_suffix(".part")
                temp.write_bytes(response.content)
                temp.replace(dest)
                break
            except (requests.RequestException, OSError) as error:
                last_error = error
        else:
            raise RuntimeError(f"Unable to load {filename}") from last_error
    return dest


@lru_cache(maxsize=None)
def still(key):
    with Image.open(source(key)) as image:
        result = image.convert("RGBA")
    cropped = result.crop(result.getbbox())
    if key == "enderman":
        # Strip stray floating purple particles so the bottom edge sits flush on the feet.
        import numpy as np
        arr = np.asarray(cropped)
        dark = (arr[:, :, 3] > 200) & (arr[:, :, :3].max(axis=2) < 65)
        ys, xs = np.where(dark)
        if len(xs):
            pad = 2
            x0 = max(0, int(xs.min()) - pad)
            y0 = max(0, int(ys.min()) - pad)
            x1 = min(cropped.width, int(xs.max()) + pad + 1)
            y1 = min(cropped.height, int(ys.max()) + 1)
            return cropped.crop((x0, y0, x1, y1))
    return cropped
