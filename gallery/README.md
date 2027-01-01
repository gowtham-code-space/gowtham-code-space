# World gallery

Open `gallery/index.html` in a browser from a local copy of this repository. The preview works offline. Use the arrows, select a thumbnail, or drag the artwork sideways. The left and right arrow keys work when the gallery has focus. Each manual selection restarts the eight-second interval. Use the pause control to stay in one world.

The [profile README](../README.md) embeds a [self-contained animated SVG](../assets/worlds.svg). It starts in the village and cycles through all seven worlds in 56 seconds. With reduced motion enabled, it shows the village. The local preview also starts paused under reduced motion and still allows manual selection.

## Artwork

The village, its animations, and its two layers of outlined lettering come from the [original village banner](../assets/village-banner.svg). The gallery places the original glyph paths above every scene in the same 896 × 336 viewBox. The original [village source list](../assets/village-sources.md) credits its renders.

The six additional scenes combine Minecraft Wiki in-game screenshots, animated and static Mojang Studios mob renders, and Java Edition 1.21.4 ocean-floor block textures. Jungle, Nether fortress, End city, Ancient city, and Nether forest use full vanilla screenshots so every structure shares a single coherent camera perspective, with animated mobs layered in place. The End city extracts its floating End ship so it hovers over reconstructed starry sky.

See the [artwork credits](sources.md) for individual files. The compiled banner embeds its artwork and uses CSS for animation. The browser preview uses local files for the controls and thumbnails.

## Rebuild

From the repository root, install the build dependencies and run the compositor.

```sh
python -m pip install Pillow numpy requests
python tools/banner/build.py
```

The first build downloads the source artwork. Subsequent builds reuse `~/.cache/gowtham-banner`. Set `BANNER_ART_CACHE` to choose another cache location. The compositor writes `assets/worlds.svg` and the six thumbnails in `gallery/thumbs/`.

Edit scene placements in [scenes.py](../tools/banner/scenes.py), terrain in [terrain.py](../tools/banner/terrain.py), and actor motion in [motion.css](../tools/banner/motion.css).
