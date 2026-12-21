"""Headless scene builder. Run via run.py from any working directory."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector, Matrix

parser = argparse.ArgumentParser()
parser.add_argument("asset")
parser.add_argument("out", type=Path)
parser.add_argument("--view", choices="ABCD", default="D")
parser.add_argument("--night", action="store_true")
parser.add_argument("--size", type=int, default=800)
parser.add_argument("--samples", type=int, default=8)
parser.add_argument("--layer")
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.render.engine = 'CYCLES'
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.resolution_percentage = 100
scene.render.resolution_x = scene.render.resolution_y = args.size
scene.world = bpy.data.worlds.new("Sky")
scene.world.color = (.055,.07,.15) if args.night else (.55,.61,.72)
scene.view_settings.view_transform = "AgX"
materials = {}
slots = {}
group = None


def section(name, anchor=(0,0,0), action=None):
    global group
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    slots[name] = dict(anchor=anchor, action=action)


style = Path(__file__).with_name("style.py")
exec(compile(style.read_text(encoding="utf-8"), str(style), "exec"), globals())


def shape(kind, pos, size, color, bevel=.012, rot=(0,0,0)):
    if kind == "box":
        bpy.ops.mesh.primitive_cube_add(size=1)
    elif kind == "round":
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.5, depth=1)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=.5)
        bpy.ops.object.shade_smooth()
    ob = bpy.context.object
    ob.data.transform(Matrix.Diagonal((*size,1)))
    ob.location = pos
    ob.rotation_euler = rot
    ob.name = group.name + "_" + kind
    ob.data.materials.append(mat(color,size))
    if kind != "oval" and bevel:
        edge = ob.modifiers.new("Soft edges","BEVEL")
        edge.width = min(bevel, min(size)*.44, .005 if color in woods else bevel)
        edge.segments = 4
        ob.modifiers.new("Normals","WEIGHTED_NORMAL")
    for old in list(ob.users_collection):
        old.objects.unlink(ob)
    group.objects.link(ob)
    return ob


def box(x,y,z,w,d,h,col,b=.012):
    return shape("box",(x,y,z),(w,d,h),col,b)


def disk(x,y,z,w,h,col):
    return shape("round",(x,y,z),(w,w,h),col)


def egg(x,y,z,w,d,h,col,rot=(0,0,0)):
    return shape("oval",(x,y,z),(w,d,h),col,rot=rot)


oak, dark, ivory, jade, clay = "walnut","endgrain","linen","jade","terracotta"


def desk(x,y,z=0):
    box(x,y,z+.755,1.66,.74,.09,oak,.03)
    for i in [-.71,.71]:
        for j in [-.26,.26]:
            box(x+i,y+j,z+.36,.08,.08,.72,dark)
    for i in [-.37,.37]:
        box(x+i,y,z+.64,.72,.61,.14,oak)
        egg(x+i,y-.32,z+.64,.07,.045,.045,dark)


def plant(x,y,z=0):
    disk(x,y,z+.145,.34,.29,clay)
    disk(x,y,z+.28,.385,.065,"terracotta")
    disk(x,y,z+.315,.32,.01,dark)
    for i in range(12):
        a = i*2.4
        r = .105 if i%2 else .065
        egg(x+r*math.cos(a),y+r*math.sin(a),z+.45+i*.014,
            .135,.056,.39,["leaf_dark","leaf_light","leaf"][i%3],(0,.95-i*.065,a))


def ring(x,y,z,radius,thickness,color,rotation=(math.pi/2,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=radius,minor_radius=thickness,
        location=(x,y,z),rotation=rotation)
    ob = bpy.context.object
    ob.data.materials.append(mat(color))
    scene.collection.objects.unlink(ob)
    group.objects.link(ob)
    bpy.ops.object.shade_smooth()


def cup(x,y,z):
    # Foot, flared outer profile, fine lip and glazed interior.
    profile = [(.021,0),(.022,.009),(.032,.015),(.041,.032),(.045,.054),
               (.049,.060),(.048,.062),(.044,.061),(.04,.053),(.035,.032),
               (.027,.018),(.016,.014)]
    verts,faces = [],[]
    n = 48
    for j,(radius,h) in enumerate(profile):
        for i in range(n):
            angle = i*math.tau/n
            verts.append((radius*math.cos(angle),radius*math.sin(angle),h))
            if j:
                a = (j-1)*n+i
                b = (j-1)*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
    faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
    mesh = bpy.data.meshes.new("Turned cup")
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(mat("celadon"))
    mesh.materials.append(mat("porcelain"))
    for face in mesh.polygons:
        face.use_smooth = True
        face.material_index = int(face.index//n in (5,6))
    ob = bpy.data.objects.new("Teacup",mesh)
    ob.location = (x,y,z)
    group.objects.link(ob)
    disk(x,y,z+.046,.076,.002,"89522e")


def tea(x,y,z=0):
    box(x,y,z+.015,.59,.36,.03,dark)
    for sign in (-1,1):
        box(x,y+.176*sign,z+.038,.59,.008,.017,oak)
        box(x+.291*sign,y,z+.038,.008,.35,.017,oak)
    c = "celadon"
    egg(x,y+.045,z+.125,.204,.175,.174,c)
    disk(x,y+.045,z+.205,.118,.023,c)
    egg(x,y+.045,z+.23,.04,.04,.035,jade)
    egg(x-.098,y+.045,z+.153,.05,.05,.143,c,(0,-.8,0))
    ring(x+.086,y+.045,z+.14,.056,.012,c)
    ring(x,y+.045,z+.215,.055,.003,"porcelain",(0,0,0))
    for i,j in [(-.22,.08),(.22,.08),(-.21,-.105),(-.07,-.105),(.07,-.105),(.21,-.105)]:
        cup(x+i,y+j,z+.03)


def lamp(x,y,z):
    disk(x,y,z+.022,.21,.044,dark)
    disk(x,y,z+.19,.032,.32,oak)
    egg(x,y,z+.36,.31,.31,.28,"lamp")


def shelf(x,y):
    for i in [-.45,.45]:
        box(x+i,y,1.02,.054,.4,2.04,dark)
    box(x,y+.19,1,.9,.03,2,dark)
    for row in range(6):
        box(x,y,.07+.39*row,.95,.42,.055,oak)
        if row == 5:
            break
        for i in range(9 if row%2 else 7):
            h = .21 + (i*3+row)%5*.026
            col = ["slate","paper","sage","terracotta","ink"][(i*3+row*2)%5]
            xx = x-.375+i*.093
            box(xx,y,.098+.39*row+h/2,.085,.29,h,col)
            box(xx,y-.146,.15+.39*row,.081,.006,.012,"brass")


def room(yue):
    section("shell")
    box(0,0,-.12,4.52,3.54,.19,dark)
    for i in range(16):
        box(0,-1.64+i*.217,-.024,4.39,.216,.048,
            "plank",.005)
    plaster = "plaster"
    box(0,1.73,1.45,4.5,.12,2.9,plaster)
    box(-2.2,-.03,1.45,.12,3.4,2.9,plaster)
    if args.view not in ("A","D"):
        box(2.2,-.03,1.45,.12,3.4,2.9,plaster)
    box(0,1.64,.08,4.35,.055,.16,oak)
    box(0,1.61,1.82,1.96,.1,1.54,"ink")
    study_window(False)
    box(0,1.49,1.057,2.07,.26,.08,"stone")
    if not yue:
        box(-1.54,1.61,1.91,.54,.055,.73,dark)
        box(-1.54,1.57,1.91,.48,.03,.67,ivory)
        egg(-1.47,1.545,2.04,.18,.012,.18,clay)
        for i in range(3):
            egg(-1.62+i*.08,1.54-.016*i,1.83-.05*i,.26,.014,.19,
                ["98bda4",jade,"334f52"][i])
    section("rug",(0,-.61,0))
    for k,col in enumerate([ivory,clay,"brass",clay]):
        disk(0,-.61,.008+k*.006,1.49-k*.085,.011,col)
    section("desk",(0,1.01,0),"learn")
    desk(0,1.01)
    section("lamp",(-.59,1,.8),"lighting")
    lamp(-.59,1,.8)
    section("tea",(.27,.98,.8),"keepsake")
    tea(.27,.98,.8)
    section("books",(1.56,1.3,0),"library")
    shelf(1.56,1.3)
    section("plant",(1.67,-.82,0),"water")
    plant(1.67,-.82)
    section("seat",(0,.27,0))
    disk(0,.27,.46,.54,.11,jade)
    for i in [-.15,.15]:
        for j in [-.15,.15]:
            box(i,.27+j,.21,.05,.05,.42,dark)
    if yue:
        section("reading",(-1.5,.11,0),"reading")
        shelf(-1.54,1.34)
        box(-1.5,.015,.32,1.04,1.09,.49,jade,.14)
        box(-1.5,.48,.75,1.07,.27,.95,jade,.13)
        for x in [-1.96,-1.04]:
            box(x,0,.56,.18,1,.42,jade,.08)
        box(-1.5,-.05,.59,.78,.8,.18,"77a38a",.09)
        box(-1.5,.21,.86,.54,.24,.46,"efb856",.11)
        for x in [-1.85,-1.15]:
            for y in [-.36,.36]:
                disk(x,y,.05,.1,.1,dark)
        section("low_table",(0,-.79,0),"chat")
        disk(0,-.79,.36,1,.09,oak)
        disk(0,-.79,.16,.34,.32,dark)
        for i,col in enumerate([jade,ivory,clay]):
            box(.12,-.79,.43+i*.05,.37,.25,.05,col)
    else:
        section("bed",(-1.49,.28,0),"lighting")
        box(-1.49,.28,.19,1.15,2.15,.38,dark,.05)
        box(-1.49,1.39,.5,1.18,.1,1,oak,.05)
        box(-1.49,.28,.48,1.14,2.1,.24,ivory,.11)
        box(-1.49,-.07,.61,1.19,1.5,.21,"sage",.1)
        box(-1.49,.56,.716,1.18,.22,.07,"silk",.034)
        for y in [-.54,-.48]:
            box(-1.49,y,.718,1.06,.03,.009,ivory)
        box(-1.49,1,.68,.92,.44,.21,ivory,.1)


def light(pos,energy,color):
    bpy.ops.object.light_add(type="AREA",location=pos)
    ob = bpy.context.object
    ob.data.energy = energy
    ob.data.size = 4
    ob.data.color = color
    ob.rotation_euler = (-Vector(pos)).to_track_quat("-Z","Y").to_euler()


builders = {"player":lambda:room(False),"yue":lambda:room(True),
            "desk":lambda:desk(0,0),"tea":lambda:tea(0,0),"plant":lambda:plant(0,0)}
section("item")
# A project recipe may register new builders or override the demo assets.
recipe = Path(__file__).with_name("recipes") / (args.asset + ".py")
if recipe.is_file():
    exec(compile(recipe.read_text(encoding="utf-8"), str(recipe), "exec"), globals())
builders[args.asset]()
light((2,-3,6),82 if args.night else 355,(1,.91,.85))
light((-3,-2,4),78 if args.night else 380,(.76,.86,1))
if args.night:
    bpy.ops.object.light_add(type="POINT",location=(-1.45,-.18,1.45) if args.asset=="yue" else (-.59,.78,1.35))
    bpy.context.object.data.energy = 65
    bpy.context.object.data.color = (1,.52,.19)
    bpy.context.object.data.shadow_soft_size = .35
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
cam.data.type = "ORTHO"
az = math.radians(34)
direction = Vector({"A":(1,-1,1),"B":(0,-1,0),"C":(0,-1,.58),
                    "D":(math.sin(az),-math.cos(az),math.tan(math.radians(14)))}[args.view]).normalized()
cam.rotation_euler = (-direction).to_track_quat("-Z","Y").to_euler()
bpy.context.view_layer.update()
points = [o.matrix_world @ Vector(v) for o in scene.objects if o.type=="MESH" for v in o.bound_box]
inv = cam.rotation_euler.to_matrix().transposed()
axes = list(zip(*(inv @ v for v in points)))
center = Vector([(min(a)+max(a))/2 for a in axes])
cam.location = inv.transposed() @ center + direction*12
cam.data.ortho_scale = max(max(a)-min(a) for a in axes[:2])*1.09
bpy.context.view_layer.update()
if args.layer and args.layer not in slots:
    raise ValueError(args.layer)
for name,slot in slots.items():
    coll = bpy.data.collections[name]
    coll.hide_render = bool(args.layer and name != args.layer)
    pt = world_to_camera_view(scene,cam,Vector(slot["anchor"]))
    slot["uv"] = [round(pt.x,5),round(1-pt.y,5)]
    slot["meshes"] = len(coll.objects)
assert all(0 < c < 1 for v in points for c in world_to_camera_view(scene,cam,v)[:2])
path = args.out.resolve()
path.mkdir(parents=True,exist_ok=True)
scene.render.filepath = str(path/"preview.png")
bpy.ops.wm.save_as_mainfile(filepath=str(path/"scene.blend"),compress=True)
bpy.ops.render.render(write_still=True)
(path/"manifest.json").write_text(json.dumps(dict(asset=args.asset,view=args.view,style="laoshi-study-v1",
    night=args.night,layer=args.layer,size=args.size,scale=cam.data.ortho_scale,
    slots={k:v for k,v in slots.items() if v["meshes"]}),indent=2))
