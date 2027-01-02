"""Original low-poly character shells and street details for the town renderer."""
import math


def decorate_rig(rig, name, index=0):
    import bpy
    from mathutils import Vector
    palette = [(0.035, 0.19, 0.48, 1), (0.55, 0.12, 0.045, 1),
               (0.045, 0.32, 0.22, 1)]
    color = palette[index % len(palette)]

    def material(label, rgba):
        m = bpy.data.materials.new(name + "_" + label)
        m.diffuse_color = rgba
        m.use_nodes = True
        p = m.node_tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value = rgba
        p.inputs["Roughness"].default_value = 0.55
        return m

    cloth = material("cloth", color)
    trim = material("trim", (0.94, 0.65, 0.16, 1))
    dark = material("rubber", (0.025, 0.035, 0.065, 1))
    col = rig["collection"]

    def box(label, parent, center, size, mat, bevel=0.04):
        x, y, z = [v / 2 for v in size]
        mesh = bpy.data.meshes.new(label)
        mesh.from_pydata([(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
                          (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)], [],
                         [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        mesh.materials.append(mat)
        ob = bpy.data.objects.new(name + "_" + label, mesh)
        col.objects.link(ob)
        ob.parent = parent
        ob.location = center
        mod = ob.modifiers.new("Rounded edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        ob.modifiers.new("Surface normals", "WEIGHTED_NORMAL")
        return ob

    parts = rig["parts"]
    torso = parts.get("Torso")
    if torso is None:
        return
    # Mesh-local bounds preserve the rig's existing animation transforms.
    for part in ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg"):
        ob = parts.get(part)
        if not ob or ob.type != "MESH":
            continue
        bounds = [Vector(v) for v in ob.bound_box]
        lo = Vector(tuple(min(v[i] for v in bounds) for i in range(3)))
        hi = Vector(tuple(max(v[i] for v in bounds) for i in range(3)))
        # Keep the original mesh transform and joint hierarchy.
        size = hi - lo
        if min(size) <= 0:
            continue
        center = (lo + hi) / 2
        mat = cloth if part in ("Torso", "Left Arm", "Right Arm") else dark
        replacement = box(part + "_shell", ob, center, size, mat, min(size) * 0.035)
        ob["town_shell_source"] = True
        ob.hide_render = True
    bounds = [Vector(v) for v in torso.bound_box]
    lo = Vector(tuple(min(v[i] for v in bounds) for i in range(3)))
    hi = Vector(tuple(max(v[i] for v in bounds) for i in range(3)))
    c = (lo + hi) / 2
    s = hi - lo
    box("badge", torso, (c.x+s.x*.24, hi.y+.025, c.z+s.z*.20),
        (s.x*.15, .05, s.z*.16), trim, .015)
    box("pack", torso, (c.x, lo.y-.16, c.z), (s.x*.68,.32,s.z*.74), dark, .08)
    box("pack_flap", torso, (c.x, lo.y-.34, c.z+s.z*.16),
        (s.x*.64,.08,s.z*.32), cloth, .035)


def street_details(scene, set_name):
    """Add original planters outside the central acting lane."""
    if set_name != "school_front":
        return
    import bpy
    def mat(name, rgba):
        m = bpy.data.materials.new(name)
        m.diffuse_color = rgba
        return m
    soil = mat("Planter terracotta", (.42,.17,.075,1))
    leaf = mat("Leaves", (.075,.30,.12,1))
    meshes = {}
    def instance(kind, name, loc, scale, material):
        if kind not in meshes:
            if kind == "cube":
                bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
            else:
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1, location=loc)
            o = bpy.context.object
            o.data.materials.append(material)
            meshes[kind] = o.data
        else:
            o = bpy.data.objects.new(name, meshes[kind])
            scene.collection.objects.link(o)
            o.location = loc
        o.name = name
        o.scale = scale
    for x in (-12, -8, 8, 12):
        instance("cube", "Street planter", (x,-5,.34), (1.3,1.3,.68), soil)
        for dx,dy,h in ((0,0,1.8),(.35,.15,1.35),(-.32,-.2,1.5)):
            instance("ico", "Planter foliage", (x+dx,-5+dy,h), (.55,.55,.85), leaf)
