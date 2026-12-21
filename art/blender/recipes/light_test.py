"""Example edit for edit.py on a generated apartment."""
for obj in scene.objects:
    if obj.type == "LIGHT" and obj.data.type == "AREA":
        obj.data.energy *= .8
scene["lighting_test"] = "80 percent fill"
