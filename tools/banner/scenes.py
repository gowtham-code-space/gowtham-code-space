"""World layouts in the village banner's 896 x 336 coordinate system.

Camera-plate scenes share one vanilla screenshot projection per world, with
original Mojang mob renders placed by bottom centre in paint order.
"""
import camera

WORLDS = {
    "jungle": ("Jungle exploration", ("#133f48", "#78ac96", "#c6cf94")),
    "nether": ("Nether fortress", ("#230e20", "#8f322e", "#f39344")),
    "end": ("End city", ("#100e1b", "#292037", "#554058")),
    "ancient": ("Ancient city", ("#06121d", "#153747", "#38615c")),
    "forest": ("Nether forest", ("#2e0e18", "#5b2434", "#1b5f5c")),
    "ocean": ("Ocean monument", ("#398f9b", "#126374", "#103e50")),
}


def jungle(s):
    s.plate(camera.jungle())
    # Vanilla adult panda (>1 dirt block tall) + baby panda roaming the bamboo floor.
    s.actor("panda", 242, 326, 72, "walk", -32, -2, 14.0, shadow=True)
    s.actor("baby-panda", 342, 322, 42, "walk", -24, 2, 12.0, shadow=True)
    # Vanilla red and blue parrots gliding across the sunlit gap and river sky.
    s.actor("parrot", 148, 122, 26, "fly", 118, -18, 8.2)
    s.actor("blue-parrot", 792, 146, 24, "fly", -96, 16, 9.6)
    s.particles("leaf", 14)


def nether(s):
    s.plate(camera.fortress())
    # Ghast drifting across the open lava sea and reversing direction at each end.
    s.actor("ghast", 118, 224, 92, "hover", 82, -26, 11.5, tint=("#8d2b24", 0.16), turn=True)
    # Wither skeleton patrolling slowly along the right foreground bridge path.
    s.actor("skeleton", 838, 310, 58, "walk", -142, -64, 22.0, shadow=True)
    # Five vanilla blazes patrolling varied routes across the fortress airspace.
    s.actor("blaze", 248, 178, 44, "fly", 34, -18, 6.2)
    s.actor("blaze", 354, 142, 42, "fly", -32, -16, 7.4)
    s.actor("blaze", 472, 168, 40, "fly", 38, -20, 5.8)
    s.actor("blaze", 612, 144, 38, "fly", -40, -14, 6.9)
    s.actor("blaze", 758, 176, 44, "fly", -34, -22, 8.0)
    s.particles("ember", 26)


def end(s):
    base, ship = camera.end_city()
    s.plate(base)
    s.floating(ship, 646, 134, 108, dy=-5, period=9.5)
    # Ten small, foot-grounded vanilla Endermen roaming open end-stone ground.
    endermen = [
        (42, 236, 21, 28, -6, 12.5),    # far-left island
        (86, 224, 19, -24, 4, 14.0),    # far-left island
        (392, 166, 17, 26, 6, 13.0),    # upper-center slope
        (428, 184, 19, -24, -4, 15.0),  # upper-center slope
        (478, 228, 22, 28, -4, 11.5),   # mid-center plateau
        (386, 304, 32, 34, -4, 12.0),   # bottom-center near base
        (512, 292, 34, 48, -8, 11.5),   # lower-mid clearing
        (702, 282, 26, -44, -6, 13.5),  # lower-mid clearing
        (792, 272, 28, 42, 8, 12.8),    # far-right plateau
        (846, 298, 30, -38, -6, 14.5),  # far-right plateau
    ]
    for x, y, h, dx, dy, period in endermen:
        s.actor("enderman", x, y, h, "walk", dx, dy, period, shadow=True)
    s.shulker(242, 260, 22)
    s.particles("end", 28)


def ancient(s):
    s.plate(camera.ancient())
    # Walking Warden roaming across the cyan-lit sculk courtyard below the portal.
    s.actor("warden", 368, 312, 86, "walk", 104, -6, 14.0, tint=("#0d2c36", 0.14), shadow=True)
    s.particles("spore", 28)


def forest(s):
    s.plate(camera.forest())
    # Crimson side: piglin, baby piglin, piglin (crossbow), and hoglin roaming.
    s.actor("piglin", 122, 316, 60, "walk", 46, -6, 11.0, tint=("#8c1d24", 0.15), shadow=True)
    s.actor("baby-piglin", 192, 314, 38, "walk", 38, -6, 10.0, tint=("#8c1d24", 0.16), shadow=True)
    s.actor("piglin-crossbow", 318, 298, 56, "walk", -36, 6, 13.0, tint=("#8c1d24", 0.16), shadow=True)
    s.actor("hoglin", 418, 294, 50, "walk", -54, 4, 13.8, tint=("#8c1d24", 0.16), shadow=True)
    # Warped side: vanilla Enderman and animated Strider roaming the clearing.
    s.actor("enderman", 538, 298, 76, "walk", 62, -10, 12.0, tint=("#0c4042", 0.12), shadow=True)
    s.actor("strider", 668, 306, 46, "walk", 60, -6, 10.5, tint=("#0f4f52", 0.10), shadow=True)
    s.particles("nether-spore", 26)


def ocean(s):
    s.rays()
    s.ground()
    s.place("monument", 291, 280, 172)
    s.place("reef", 719, 282, 92)
    for x,y,h in [(41,280,44),(60,287,32),(551,277,33),(863,285,48)]:
        s.place("kelp",x,y,h)
    for x,y,h in [(47,274,23),(99,306,32),(129,299,23),(500,284,24),
                  (589,300,31),(627,293,23),(788,279,20),(834,304,35)]:
        s.place("brain" if x%2 else "coral", x,y,h)
    for x,y,h in [(523,284,18),(745,266,15),(74,289,17)]:
        s.lantern(x,y,h,sea=True)
    s.actor("guardian", 637, 227, 58, "swim", -82, -9, 12)
    s.actor("guardian", 193, 185, 39, "swim", -65, 11, 9)
    for x,y,h,dx in [(713,174,16,-40),(742,181,14,-49),(758,163,12,-37),
                       (390,272,15,-43),(419,268,11,-36)]:
        s.actor("fish" if h%2==0 else "butterfly",x,y,h,"swim",dx,3,6+h/4)
    s.particles("bubble", 26)
