"""Daylight through the window, dim fill from the rest of the flat, warm pools at night."""
import math

import bpy
from mathutils import Vector

from stage import backstage, opts, scene, visible_meshes
import stage


def world(strength, colour):
    sky = scene.world = bpy.data.worlds.new("Sky")
    ground = next(n for n in sky.node_tree.nodes if n.type == "BACKGROUND")
    ground.inputs["Color"].default_value = (*colour, 1)
    ground.inputs["Strength"].default_value = strength


def lamp(kind, at, energy, colour, aim=None, **settings):
    data = bpy.data.lights.new(kind.title(), kind)
    data.energy, data.color = energy, colour
    for key, value in settings.items():
        setattr(data, key, value)
    ob = bpy.data.objects.new(kind.title(), data)
    ob.location = at
    if aim is not None:
        ob.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = False
    # Lights belong to the section being built, so a layer can carry its own lamp.
    (bpy.data.collections[stage.current()] if stage.slots else scene.collection).objects.link(ob)
    return ob


def area(at, aim, energy, colour, size, spread=180):
    lit = lamp("AREA", at, energy, colour, aim, shape="RECTANGLE", spread=math.radians(spread))
    lit.data.size, lit.data.size_y = size
    return lit


def room(opening):
    """Light a closed room. `opening` is what rooms.shell returns."""
    night = opts.night
    world(.3 if night else .8, (.25, .26, .33) if night else (.93, .92, .91))
    size = (opening.width, opening.height)
    outside = opening.centre - opening.inward * .12
    day = area(outside, outside + opening.inward - Vector((0, 0, .22)), 17 if night else 120,
         (.42, .55, .95) if night else (.86, .92, 1), size)
    # The panel sits closer than any sky, so keep it off the frame and the outer reveal.
    day.light_linking.receiver_collection = bpy.data.collections.new("Daylight spares")
    day["daylight"] = True
    # What the open side of the flat returns. It keeps the near faces readable.
    area((.5, -1.66, 1.75), (.1, 1.5, .9), 10 if night else 15,
         (.78, .76, .9) if night else (1, .965, .95), (3.2, 2))
    area((2.15, -.6, 1.3), (-1.4, -.6, .6), 4 if night else 6,
         (.78, .76, .9) if night else (1, .965, .95), (2, 2))
    if not night:
        toward_room = opening.inward + opening.along * .42 - Vector((0, 0, .62))
        sun = lamp("SUN", outside, 1., (1, .95, .88), outside + toward_room)
        sun.data.angle = math.radians(7)


def settle():
    """Keep the daylight panel off every frame and reveal, including ones added after the shell."""
    for day in [o for o in scene.objects if "daylight" in o]:
        spared = day.light_linking.receiver_collection
        for ob in scene.objects:
            if "outside" in ob and ob.name not in spared.objects:
                spared.objects.link(ob)
                spared.collection_objects[-1].light_linking.link_state = "EXCLUDE"


def pool(at, aim, energy=14, size=.6):
    """Warm lamplight on a work surface after dark."""
    if opts.night:
        area(at, aim, energy, (1, .56, .25), (size, size), 150)


def still_life():
    """Soft window light from the left for a piece standing alone."""
    night = opts.night
    meshes = visible_meshes()
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    low, high = (Vector([f(p[i] for p in points) for i in range(3)]) for f in (min, max))
    centre, reach = (low + high) / 2, (high - low).length
    world(.12 if night else .5, (.3, .36, .55) if night else (.93, .94, 1))
    power = reach ** 2
    area(centre + Vector((-.75, -.5, 1.6)) * reach, centre, (6 if night else 46) * power,
         (.5, .6, 1) if night else (.95, .97, 1), (reach * 1.7, reach * 1.7))
    area(centre + Vector((1.6, -1.2, .7)) * reach, centre, (20 if night else 13) * power,
         (1, .6, .3) if night else (1, .92, .84), (reach * 1.6, reach * 1.6))
    bpy.ops.mesh.primitive_plane_add(size=reach * 12, location=(centre.x, centre.y, low.z))
    floor = backstage(bpy.context.object)
    floor.name = "Contact shadow"
    floor.is_shadow_catcher = True
