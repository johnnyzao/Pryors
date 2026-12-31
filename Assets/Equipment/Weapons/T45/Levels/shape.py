"""Numbers shared by the painter and the builder of the T-45 levels. Weapon centimetres."""
import math
# patch: x0, y0 (from the bottom), width, height in pixels of 1024
PATCH = dict(face=(0, 0, 512, 640), blued=(0, 640, 512, 384), leather=(512, 0, 512, 512), dark=(512, 512, 256, 512), blued_e=(768, 512, 64, 512),
             dark_e=(832, 512, 64, 512), cord=(896, 512, 64, 512), hole=(960, 768, 64, 256), leather_e=(960, 512, 64, 256))
FACE = 30.   # pixels for each cm of the drum face
LEATHER = 34.
K = 1.25                      # the drum of the VX-9, this much larger for sixty-five rounds of .45
CENTRE = (19.32, -6.0)        # its axis, along the barrel
NECK = 1.84 * K               # half width of its neck
BOOT_AT = (-27.9, -.9)        # middle of the leather patch
BOOT_REAR, BOOT_FRONT = ((-32.85, 0, -1.7), (-1, 0, -.085)), ((-22.6, 0, 0), (1, 0, -.18))
seam = lambda x: 1. + (x + 31) * .30
HOLES = [-31 + 1.2 * i for i in range(7)]
