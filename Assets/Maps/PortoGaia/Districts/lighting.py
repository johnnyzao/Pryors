"""Short-range lights fitted to the installed Porto fixtures.

Run after the hall replacements, market trim, StreetLinks and courts. All
source points are local metres. The caller owns the level save and reload.
"""
from collections import Counter
import json
import math
from pathlib import Path


TAG = "PortoDistrictLights"
ROOT = Path(__file__).resolve().parents[1]
HALLS = {
    "Stadium": ("Stadium/Grand", "Porto23_Stadium"),
    "Music": ("CasaDaMusica/Detail", "Porto22_CasaDaMusica"),
    "Station": ("StationHall", "Porto05_SaoBento"),
    "Bookshop": ("LiteraryDetail/BookshopHall", "Porto11_Bookshop"),
}

# Undersides of the porcelain bars and opal lanterns in MarketsDetail/architecture.py.
# Beira Rio's suspended rings already have individual emitters in the level.
MARKETS = {
    "BolhaoTrading": json.loads((ROOT / "MarketsDetail/Large/bolhao_large.json").read_bytes())["lights"],
    "BolhaoFronts": [(x, y, 2.83) for x in (-2.83, 2.83) for y in (-9.88, 9.88)],
    "BeiraRioFronts": [(x, y, 2.46) for x in (-2.31, 2.31) for y in (-6.16, 7.16)],
}


def mounting_height(group, y, z, scale):
    """Measure from the walking surface below each fitting, before scaling."""
    if group == "Music":
        if z>5.34:
            # The eight upper pendants light the gallery deck, not the foyer.
            return (z-5.34)*scale
        # Match the two internal flights in hall_music.py.
        steps = max(0, min(17, 1 + math.floor((y+1.85)/(3.41/16))))
        z -= 1.86 - (1.86-.025)*steps/17
    elif group == "Station":
        z -= .04
    return z*scale


def settings(group, height):
    """Lumens, kelvin, attenuation and draw distance in centimetres."""
    if group == "Street":
        return 660, 3800, 575, 1750
    if group.endswith("Fronts"):
        return 285, 3600, 400, 1550
    if group == "BolhaoTrading":
        return 420, 3950, 365, 1650
    if group == "Stadium":
        # The four exterior lamps sit immediately above the enamel numbers.
        # Keep the white lettering legible in shade without dimming the halls.
        if height > 4:
            return 160, 3800, 420, 1550
        if height < 3 or math.isclose(height, 3.125, abs_tol=.01):
            return 350, 3800, 355, 1000
        return 810, 3950, 480, 1120
    # Start with Beira Rio's 1250 lm at 3.27 m and account for the higher
    # mounting of the enlarged halls. Leave daylight and exposure untouched.
    lumens = min(2600, round(1250*(height/3.27)**2))
    if group == "Station":
        return lumens, 3950, min(925, round(100*height+440)), 2250
    if group == "Music":
        return min(1280,lumens), 3950, min(620, round(100*height+160)), 1850
    return lumens, 3950, min(740, round(100*height+210)), 1850


def fixtures(actors):
    """Use fitted actor and instance transforms including the non-uniform scale."""
    by_label = {a.get_actor_label(): a for a in actors}
    sites, missing = [], []
    for group, (folder, label) in HALLS.items():
        file = ROOT / folder / "lights.json"
        if not file.exists():
            missing.append(group)
            continue
        points = json.loads(file.read_bytes())
        assert points and label in by_label, label
        sites.append((group, by_label[label].get_actor_transform(), points))
    for group, points in MARKETS.items():
        host = by_label.get("PortoMarketDetail_"+group)
        if host is None:
            missing.append(group)
            continue
        assert host.actor_has_tag("PortoMarketDetail")
        sites.append((group, host.get_actor_transform(), points))

    # Read actual surviving lamp instances, never proposed street groups.
    # StreetLamp/final/build.py places the lens 98 cm along the arm.
    for actor in actors:
        district = any(actor.actor_has_tag(tag) for tag in
                       ("PortoStationWalk","PortoArcades","PortoMarketWalk","PortoMorroWalk","PortoMusicSquare"))
        if not district and not any(actor.actor_has_tag(tag) for tag in
                                    ("PortoStreetLinks","PortoCourts")):
            continue
        comp = actor.get_editor_property("pieces")
        if comp.get_editor_property("static_mesh").get_name() != "SM_StreetLamp":
            continue
        for i in range(comp.get_instance_count()):
            t = comp.get_instance_transform(i, world_space=True)
            p = t.translation
            if district or (-5500 < p.x < 6100 and -73000 < p.y < -52000):
                sites.append(("Street", t, [(.98, 0, 4.40)]))
    # Actor iteration order can change when a map is reloaded. Sort by pole
    # position so labels never depend on rounding a transformed lens centre.
    sites.sort(key=lambda item: (item[0], item[1].translation.x, item[1].translation.y))
    return sites, missing


def schedule(ue, actors):
    sites, missing = fixtures(actors)
    existing = [a.get_actor_location() for a in actors
                if isinstance(a, (ue.PointLight, ue.SpotLight, ue.RectLight)) and not a.actor_has_tag(TAG)]
    expected, covered, indices = {}, Counter(), Counter()
    for group, transform, points in sites:
        for x, y, z in points:
            assert all(math.isfinite(v) for v in (x, y, z)) and z > 0, (group, x, y, z)
            p = transform.transform_location(ue.Vector(100*x, 100*y, 100*z))
            if any((p-q).length() < 175 for q in existing):
                covered[group] += 1
                continue
            # A second pass must replace just our own lights. Do not mask a
            # duplicated fixture in the source or a double-installed prop.
            assert all((p-q).length() > 65 for _, q, _ in expected.values()), (group, p)
            indices[group] += 1
            key = f"{TAG} {group} {indices[group]:02d}"
            height = mounting_height(group, y, z, transform.scale3d.z)
            expected[key] = (group, p, settings(group, height))
    return expected, missing, dict(covered)


def properties(ue, values):
    lumens, kelvin, radius, limit = values
    return dict(intensity_units=ue.LightUnits.LUMENS, use_inverse_squared_falloff=True,
                use_temperature=True, temperature=kelvin, intensity=lumens,
                attenuation_radius=radius, source_radius=9., max_draw_distance=limit,
                max_distance_fade_range=min(450., limit*.30), cast_shadows=False,
                affect_translucent_lighting=False, indirect_lighting_intensity=0.,
                volumetric_scattering_intensity=0.)


def place(ue):
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() == "PortoGaia"
    editor = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    actors = editor.get_all_level_actors()
    expected, _, _ = schedule(ue, actors)
    old = [a for a in actors if a.actor_has_tag(TAG)]
    if old:
        assert editor.destroy_actors(old)
    for label, (_, p, values) in expected.items():
        actor = editor.spawn_actor_from_class(ue.PointLight, p, ue.Rotator())
        actor.set_actor_label(label)
        actor.set_editor_property("tags", ["FozWorld", TAG])
        light = actor.get_component_by_class(ue.PointLightComponent)
        light.set_mobility(ue.ComponentMobility.MOVABLE)
        for key, value in properties(ue, values).items():
            light.set_editor_property(key, value)
    editor.select_nothing()
    return verify(world)


def verify(world):
    import unreal as ue

    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
    expected, missing, covered = schedule(ue, actors)
    assert not missing, missing
    counts = Counter()
    for actor in actors:
        if not actor.actor_has_tag(TAG):
            continue
        assert actor.get_world() == world and actor.actor_has_tag("FozWorld")
        group, p, values = expected.pop(actor.get_actor_label())
        light = actor.get_component_by_class(ue.PointLightComponent)
        assert light and light.get_editor_property("mobility") == ue.ComponentMobility.MOVABLE
        assert (actor.get_actor_location()-p).length() < .2, (group, p)
        for key, value in properties(ue, values).items():
            actual = light.get_editor_property(key)
            assert actual == value, (group, key, actual, value)
        counts[group] += 1
    assert not expected, list(expected)
    return dict(lights=sum(counts.values()), groups=dict(counts), missing=missing,
                already_lit=covered, shadows=0)
