"""Geometry primitives. All UVs are in metres so materials keep their real scale."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

from stage import add, scene
from style import mat


def rng(*seed):
    return random.Random(repr(seed))


def material(value):
    return mat(*value) if isinstance(value, tuple) else mat(value) if isinstance(value, str) else value


def curve(points, n=24):
    """Catmull-Rom through control points of any dimension."""
    pts = [Vector(p) for p in points]
    pts = [2 * pts[0] - pts[1], *pts, 2 * pts[-1] - pts[-2]]
    spans = len(pts) - 3
    out = []
    for i in range(n + 1):
        t = i / n * spans
        k = min(int(t), spans - 1)
        t -= k
        a, b, c, d = pts[k:k + 4]
        out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                         + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def tidy(mesh):
    """Join touching patches and point every face outwards."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()


class Builder:
    """Collects several parts with different materials into one object."""

    def __init__(self):
        self.verts, self.faces, self.uvs, self.slots, self.materials = [], [], [], [], []

    def slot(self, value):
        m = material(value)
        if m not in self.materials:
            self.materials.append(m)
        return self.materials.index(m)

    def patch(self, verts, faces, uvs, finish):
        base, slot = len(self.verts), self.slot(finish)
        self.verts += [tuple(v) for v in verts]
        self.faces += [tuple(base + i for i in f) for f in faces]
        self.uvs += uvs
        self.slots += [slot] * len(faces)

    def grid(self, rows, finish, closed=False, size=None):
        """Skin a rectangular array of points. `size` gives the UV extent, otherwise it is measured."""
        n, m = len(rows), len(rows[0])
        along = [0.]
        for a, b in zip(rows, rows[1:]):
            along.append(along[-1] + (Vector(b[m // 2]) - Vector(a[m // 2])).length)
        middle = rows[n // 2]
        across = [0.]
        for a, b in zip(middle, [*middle[1:], middle[0]]):
            across.append(across[-1] + (Vector(b) - Vector(a)).length)
        if size:
            along = [a / along[-1] * size[0] for a in along]
            across = [a / across[m - 1] * size[1] for a in across]
        faces, uvs = [], []
        for i in range(n - 1):
            for j in range(m if closed else m - 1):
                k = (j + 1) % m
                faces.append((i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j))
                uvs += [(along[i], across[j]), (along[i], across[j + 1]),
                        (along[i + 1], across[j + 1]), (along[i + 1], across[j])]
        self.patch([p for row in rows for p in row], faces, uvs, finish)

    def fan(self, ring, finish, flip=False):
        ring = [Vector(p) for p in ring]
        centre = sum(ring, Vector((0, 0, 0))) / len(ring)
        axis = max(range(3), key=lambda a: -max(abs(p[a] - centre[a]) for p in ring))
        flat = [i for i in range(3) if i != axis]
        n = len(ring)
        faces = [(n, (i + 1) % n, i) if flip else (n, i, (i + 1) % n) for i in range(n)]
        pts = [*ring, centre]
        self.patch(pts, faces, [(pts[i][flat[0]], pts[i][flat[1]]) for f in faces for i in f], finish)

    def box(self, centre, size, finish, grain=None, matrix=Matrix.Identity(4)):
        """Timber runs along the longest side unless `grain` names an axis."""
        grain = "xyz".index(grain) if grain else max(range(3), key=size.__getitem__)
        c, half = Vector(centre), Vector(size) / 2
        verts = [matrix @ (c + Vector((half.x * x, half.y * y, half.z * z)))
                 for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        uvs = []
        for index, face in enumerate(faces):
            normal = index // 2
            for i in face:
                p = (i >> 2 & 1, i >> 1 & 1, i & 1)
                local = [(p[a] - .5) * size[a] for a in range(3)]
                others = [a for a in range(3) if a != normal]
                if normal == grain:  # end grain, compressed so it reads as pores
                    uvs.append((local[others[0]] * .2 + .4, local[others[1]] * 2.5))
                else:
                    other = next(a for a in others if a != grain)
                    uvs.append((local[grain], local[other] + index * .31))
        self.patch(verts, faces, uvs, finish)

    def prism(self, outline, z0, z1, finish):
        """Extrude a counter-clockwise outline in XY."""
        low, high = [[(x, y, z) for x, y in outline] for z in (z0, z1)]
        self.grid([low, high], finish, closed=True)
        self.fan(low, finish, flip=True)
        self.fan(high, finish)

    def build(self, name, bevel=0., smooth=40, segments=2, subdivide=0, matrix=Matrix.Identity(4)):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        layer = mesh.uv_layers.new(name="Metres")
        layer.data.foreach_set("uv", [c for uv in self.uvs for c in uv])
        for m in self.materials:
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index", self.slots)
        mesh.polygons.foreach_set("use_smooth", [True] * len(self.faces))
        tidy(mesh)
        mesh.set_sharp_from_angle(angle=math.radians(smooth))
        ob = bpy.data.objects.new(name, mesh)
        if subdivide:
            mod = ob.modifiers.new("Smooth", "SUBSURF")
            mod.levels = mod.render_levels = subdivide
        if bevel:
            mod = ob.modifiers.new("Eased edges", "BEVEL")
            mod.width, mod.segments, mod.limit_method = bevel, segments, "ANGLE"
            mod.harden_normals = True
        return add(ob, matrix)


def box(x, y, z, w, d, h, finish, edge=.002, grain=None, rot=(0, 0, 0)):
    """A board or block by its centre, with edges eased like planed timber."""
    b = Builder()
    b.box((0, 0, 0), (w, d, h), finish, grain)
    turn = Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
    return b.build("Board", min(edge, min(w, d, h) * .4), matrix=Matrix.Translation((x, y, z)) @ turn)


def lathe(profile, finish, at=(0, 0, 0), segments=96, name="Turned", wobble=0., split=None):
    """Revolve (radius, height) points. `split` maps a profile index range to another finish."""
    b = Builder()
    seed = rng(name, at).random() * 50
    rows = []
    for r, h in profile:
        row = []
        for i in range(segments):
            a = i * math.tau / segments
            out = r * (1 + wobble * noise.noise((math.cos(a) + seed, math.sin(a), h * 14)))
            row.append((out * math.cos(a), out * math.sin(a), h))
        rows.append(row)
    parts = split or [(0, len(rows) - 1, finish)]
    for start, stop, surface in parts:
        b.grid(rows[start:stop + 1], surface, closed=True)
    if profile[0][0] > 1e-4:
        b.fan(rows[0], parts[0][2], flip=True)
    if profile[-1][0] > 1e-4:
        b.fan(rows[-1], parts[-1][2])
    return b.build(name, smooth=50, matrix=Matrix.Translation(at))


def disk(x, y, z, w, h, finish):
    r, e = w / 2, min(.002, h / 3)
    return lathe([(r - e, -h / 2), (r, -h / 2 + e), (r, h / 2 - e), (r - e, h / 2)], finish, (x, y, z))


def tube(path, widths, heights, up=(0, 0, 1), square=2., sides=20):
    """Cross-sections for a swept bar. square=2 is an ellipse, 5 is a softened rectangle."""
    path = [Vector(p) for p in path]
    up = Vector(up)
    n = len(path) - 1

    def value(v, i):
        if not isinstance(v, (list, tuple)):
            return v
        t = i / n * (len(v) - 1)
        k = min(int(t), len(v) - 2)
        return v[k] + (v[k + 1] - v[k]) * (t - k)
    rows = []
    for i, p in enumerate(path):
        ahead = (path[min(i + 1, n)] - path[max(i - 1, 0)]).normalized()
        side = ahead.cross(up).normalized()
        over = side.cross(ahead)
        w, h = value(widths, i) / 2, value(heights, i) / 2
        row = []
        for j in range(sides):
            a = (j + .5) * math.tau / sides
            c, s = math.cos(a), math.sin(a)
            row.append(p + side * math.copysign(abs(c) ** (2 / square), c) * w
                       + over * math.copysign(abs(s) ** (2 / square), s) * h)
        rows.append(row)
    return rows


def sweep(path, widths, heights, finish, up=(0, 0, 1), square=5., sides=20, name="Bent", caps=True):
    b = Builder()
    rows = tube(path, widths, heights, up, square, sides)
    b.grid(rows, finish, closed=True)
    if caps:
        b.fan(rows[0], finish, flip=True)
        b.fan(rows[-1], finish)
    return b.build(name, smooth=48)


def cushion(w, d, h, finish, at=(0, 0, 0), seed=0, plump=.42, crease=.004, pinch=.03, flat_base=False,
            piping=None, n=56, rot=(0, 0, 0)):
    """Stuffed fabric. Corners stay thin, sides pull in between them and the faces wrinkle."""
    offset = rng("cushion", seed).random() * 90
    b = Builder()

    def point(i, j, top):
        u, v = 2 * i / n - 1, 2 * j / n - 1
        body = max(0, (1 - abs(u) ** 3.2) * (1 - abs(v) ** 3.2)) ** plump
        x = u * w / 2 * (1 - pinch * (1 - v * v) * abs(u))
        y = v * d / 2 * (1 - pinch * (1 - u * u) * abs(v))
        pull = noise.noise((x * 9 + offset, y * 9, top)) * .6 + noise.noise((x * 26, y * 26 + offset, top)) * .4
        rim = 1 - body
        z = h / 2 * body + crease * pull * (body > 0) * (1 + 1.5 * rim)
        if not top:
            z = -h * .12 * body if flat_base else -z
        return (x, y, z)
    for top in (True, False):
        rows = [[point(i, j, top) for i in range(n + 1)] for j in range(n + 1)]
        b.grid(rows if not top else [r[::-1] for r in rows], finish)
    spin = Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
    matrix = Matrix.Translation(at) @ spin
    ob = b.build("Cushion", smooth=80, matrix=matrix)
    if piping:
        rim = [(i, 0) for i in range(n)] + [(n, i) for i in range(n)]
        rim += [(n - i, n) for i in range(n)] + [(0, n - i) for i in range(n)]
        loop = [point(i, j, True) for i, j in rim]
        rope = Builder()
        rope.grid(tube([*loop, loop[0], loop[1]], piping, piping, sides=8), finish, closed=True)
        rope.build("Piping", smooth=80, matrix=matrix)
    return ob


def panel(corners, finish, name="Panel"):
    """A flat sheet with UVs covering 0 to 1."""
    b = Builder()
    b.patch(corners, [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], finish)
    return b.build(name)


def moulding(start, end, profile, finish, name="Moulding"):
    """Run a (depth, height) profile in a straight line. Depth points to the left of travel."""
    a, b_ = Vector(start), Vector(end)
    run = b_ - a
    inward = Vector((-run.y, run.x, 0)).normalized()
    ends = [[p + inward * d + Vector((0, 0, h)) for d, h in profile] for p in (a, b_)]
    b = Builder()
    b.grid(ends, finish, closed=True)
    b.fan(ends[0], finish, flip=True)
    b.fan(ends[1], finish)
    return b.build(name, smooth=30)


def drape(rows, colliders, finish, frames=70, thick=.02, weight=.35, stiffness=12., name="Cloth"):
    """Let a sheet fall over some objects, then keep the settled shape as ordinary geometry."""
    b = Builder()
    b.grid(rows, finish)
    ob = b.build(name, smooth=180)
    for solid in colliders:
        hit = solid.modifiers.new("Collision", "COLLISION")
        hit.id_data.collision.thickness_outer = .006
        hit.id_data.collision.cloth_friction = 22
    cloth = ob.modifiers.new("Cloth", "CLOTH")
    cloth.settings.quality = 8
    cloth.settings.mass = weight
    cloth.settings.tension_stiffness = cloth.settings.compression_stiffness = stiffness
    cloth.settings.shear_stiffness = stiffness / 2
    cloth.settings.bending_stiffness = .6
    cloth.settings.air_damping = 3
    cloth.collision_settings.use_self_collision = True
    cloth.collision_settings.self_distance_min = .008
    cloth.collision_settings.distance_min = .006
    cloth.point_cache.frame_end = frames
    for frame in range(1, frames + 1):
        scene.frame_set(frame)
    settled = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear()
    ob.data = settled
    for solid in colliders:
        solid.modifiers.remove(solid.modifiers["Collision"])
    scene.frame_set(1)
    body = ob.modifiers.new("Filling", "SOLIDIFY")
    body.thickness, body.offset = thick, 1
    soft = ob.modifiers.new("Smooth", "SUBSURF")
    soft.levels = soft.render_levels = 2
    return ob
