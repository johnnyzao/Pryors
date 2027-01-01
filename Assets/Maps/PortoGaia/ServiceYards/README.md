# Porto service yards

The [survey](yards.json) places up to eight single-occupant hiding places per
bank against closed side walls. Each entry gives the River lot, wall index,
distance along that edge, nearest approach street, and the actor's east,
south, floor and yaw in metres and degrees. The sampled approach starts
1.70 m in front of the actor, within reach of Use, and ends on the footway.

The [approved dumpster](../../../Environments/Street/Dumpster/README.md) is
the same replicated actor used in the TestZone. Keep its two mesh components,
hinge, full scale, collision, sound and interaction. Its floor pivot is
1.35 m off the wall so the lid can open backwards. The exit and climbing
space stays clear in front. No extra static copy is needed.

Run `python -B Assets/Maps/PortoGaia/ServiceYards/check_yards.py` with NumPy
and Shapely 2.2. It checks all 16 positions against the terrain, grass,
openings, site reservations, street furniture, routes and extra details.
Recheck the survey after any change to the streets, sites or terrain.

In the loaded editor world add StreetLinks and ServiceYards to the Python
path. Install after the street details and laundry with
`install_yards.place()`. It replaces only actors tagged `PortoServiceYards`.
The map owner saves and reopens the level. Compare
`install_yards.verify(world)` with the first report excluding `omitted`.
The checks cover the four wheels, overhead volume, five landings and path
for every accepted actor. The reports list the installed lot numbers.

In Development confirm Use from local X +135 cm on the ground, entry and
exit, the lid and occupancy from both sides of a network connection.
Editor checks alone cannot confirm server behaviour or frame cost.
