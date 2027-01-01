"""Frame vanilla screenshots and extract moving details in their camera coordinates."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from art import still

SIZE = (896, 336)
RESAMPLE = Image.Resampling.LANCZOS
Y, X = np.mgrid[:SIZE[1], :SIZE[0]]


def frame(key, focus, mirror=False):
    image = still(key).convert("RGB")
    if mirror:
        image = ImageOps.mirror(image)
    return ImageOps.fit(image, SIZE, method=RESAMPLE, centering=(.5, focus))


def rgb(values):
    return Image.fromarray(np.clip(values, 0, 255).astype("uint8"), "RGB")


def light(image, gamma=1., gains=(1., 1., 1.)):
    pixels = np.asarray(image.convert("RGB")) / 255.
    return rgb(255 * pixels ** gamma * gains)


def polygon_mask(size, points):
    mask = Image.new("L", size)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return mask


def jungle():
    # The creek is seen around an actual close bamboo stem. Its contour is
    # also the join between the two plates, with both cameras at ground level.
    grove = still("grove").convert("RGB").resize((760, 428), RESAMPLE)
    grove = grove.crop((0, 41, 760, 377))
    river = still("river").convert("RGB").resize((520, 520), RESAMPLE)
    base = Image.new("RGB", SIZE)
    base.paste(river.crop((190, 104, 520, 440)), (566, 0))
    edge = [(0, 0), (680, 0), (688, 49), (698, 110), (704, 155),
            (713, 209), (721, 258), (730, 303), (738, 336), (0, 336)]
    base.paste(grove, (0, 0), polygon_mask(grove.size, edge))

    # Place one near stem at the far edge to frame the gap in the canopy.
    stem = [(70, 0), (104, 0), (99, 48), (92, 98), (81, 165),
            (71, 226), (54, 336), (18, 336), (30, 251), (43, 173), (57, 85)]
    mask = polygon_mask(grove.size, stem)
    base.paste(grove.crop((15, 0, 106, 336)), (819, 0), mask.crop((15, 0, 106, 336)))
    pixels = np.asarray(base, dtype=float)
    # Backlight comes through the same gap as the sun in the source.
    haze = np.exp(-((X-248)/169)**2-((Y-28)/102)**2)
    beam = np.exp(-((X-244+(Y-33)*.35)/39)**2) * np.exp(-Y/176)
    mix = np.minimum(.45, .32*haze + .11*beam)[:, :, None]
    shade = .89 + .11*np.exp(-((X-400)/455)**2)
    return rgb(pixels * shade[:, :, None] * (1-mix) + [255, 218, 141]*mix)


def fortress():
    # Rebalance the captured biome fog. Brick, fire and lava keep their
    # original local contrast and all architecture shares the same projection.
    image = frame("fortress", .70, mirror=True)
    pixels = np.asarray(image, dtype=float)
    red, green, blue = pixels.transpose(2, 0, 1)
    fog = np.maximum(0, np.minimum(green, blue) - red)
    pixels += fog[:, :, None] * [1.75, -.71, -.76]
    graded = light(rgb(pixels), .88, (1.06, .94, .91))
    # Seamlessly erase the static in-game Blaze and glow halo by interpolating
    # clean nether-brick bridge rows along the bridge perspective slope (dy/dx=0.34).
    arr = np.asarray(graded, dtype=float).copy()
    slope = 0.34
    x_l, x_r = 572, 682
    out_arr = arr.copy()
    for x in range(x_l, x_r + 1):
        t = (x - x_l) / (x_r - x_l)
        for y_base in range(180, 265):
            y_l = int(round(y_base - slope * (x - x_l)))
            y_r = int(round(y_base + slope * (x_r - x)))
            if 0 <= y_l < 336 and 0 <= y_r < 336:
                left_col = arr[y_l, x_l - 8 + ((x - x_l) % 12)]
                right_col = arr[y_r, x_r + ((x - x_l) % 12)]
                out_arr[y_base, x] = left_col * (1 - t) + right_col * t
    mask_im = Image.new("L", SIZE, 0)
    md = ImageDraw.Draw(mask_im)
    md.polygon([(588, 190), (674, 214), (678, 258), (598, 238)], fill=255)
    md.ellipse((594, 182, 678, 254), fill=255)
    mask_im = mask_im.filter(ImageFilter.GaussianBlur(radius=6))
    m = np.asarray(mask_im, dtype=float)[:, :, None] / 255.0
    res = np.clip(arr * (1 - m) + out_arr * m, 0, 255).astype("uint8")
    # Clear the tiny leftover pink ash speck at (610, 252)
    res[248:257, 605:616] = res[248:257, 592:603]
    return Image.fromarray(res)


def end_city():
    # Extract the ship and reconstruct the sky behind it seamlessly from its
    # surrounding border pixels so no rectangular patch shows when hovering.
    capture = still("end-city").convert("RGB")
    scale = 896 / capture.width
    capture = capture.resize((896, round(capture.height*scale)), RESAMPLE)
    x0, y0, x1, y1 = (572, 34, 703, 167)
    ship_rgb = np.asarray(capture.crop((x0, y0, x1, y1)), dtype=float)
    peak = ship_rgb.max(axis=2)
    alpha = np.clip((peak - 22) * 18, 0, 255).astype("uint8")
    # Fill dark interior hull/mast holes while keeping the outer sky clean.
    ship = Image.fromarray(np.dstack([ship_rgb.astype("uint8"), alpha]), "RGBA")
    bbox = ship.getbbox()
    ship = ship.crop(bbox)

    # Smoothly interpolate the sky behind the removed ship from its 4 edges.
    arr = np.asarray(capture, dtype=float).copy()
    h, w = y1 - y0, x1 - x0
    top = arr[max(0, y0-1), x0:x1]
    bot = arr[min(arr.shape[0]-1, y1), x0:x1]
    left = arr[y0:y1, max(0, x0-1)]
    right = arr[y0:y1, min(arr.shape[1]-1, x1)]
    tx = np.linspace(0, 1, w)[None, :, None]
    ty = np.linspace(0, 1, h)[:, None, None]
    vert = top[None, :, :] * (1 - ty) + bot[None, :, :] * ty
    horiz = left[:, None, :] * (1 - tx) + right[:, None, :] * tx
    # Blend both directions with a tiny corner correction (Coons patch).
    c00, c10, c01, c11 = top[0], top[-1], bot[0], bot[-1]
    corners = (c00 * (1-tx) * (1-ty) + c10 * tx * (1-ty)
               + c01 * (1-tx) * ty + c11 * tx * ty)
    patch = vert + horiz - corners
    arr[y0:y1, x0:x1] = np.clip(patch, 0, 255)
    capture = rgb(arr)

    base = light(capture.crop((0, 83, 896, 419)), .76, (1., .99, 1.05))
    graded = light(ship, .78, (1., .99, 1.05)).convert("RGBA")
    graded.putalpha(ship.getchannel("A"))
    return base, graded


def ancient():
    return light(frame("cavern", .67, mirror=True), .73, (.93, 1.02, 1.04))


def forest():
    return light(frame("boundary", .70), .93, (.91, .98, 1.03))
