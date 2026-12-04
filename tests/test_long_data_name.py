"""Run with Blender 4.3+: blender -b --factory-startup --python-exit-code 1 --python tests/test_long_data_name.py."""
import shutil
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy

addon_dir = Path(__file__).resolve().parents[1]
module_name = "auto_sync_object_data_names"
# Load the checkout under a valid add-on module name, without modifying
# Blender's persistent add-on or preferences folders.
addon_temp = TemporaryDirectory()
addon_copy = Path(addon_temp.name) / module_name
addon_copy.mkdir()
for file in ("__init__.py", "core.py", "prefs.py"):
    shutil.copyfile(addon_dir / file, addon_copy / file)
sys.path.insert(0, addon_temp.name)
bpy.ops.preferences.addon_enable(module=module_name)
prefs = bpy.context.preferences.addons[module_name].preferences
prefs.prefix = "mesh_"
prefs.multi_user_warning = False

obj = bpy.context.active_object
view = next(area for area in bpy.context.screen.areas if area.type == "VIEW_3D")


def sync(operator):
    with bpy.context.temp_override(area=view):
        assert operator() == {"FINISHED"}


obj.name = "Ordinary"
sync(bpy.ops.object.sync_object_data_name)
assert obj.data.name == "mesh_Ordinary"

# A real collision on a representable name should still be resolved.
other = bpy.data.meshes.new("mesh_Conflicting")
obj.name = "Conflicting"
sync(bpy.ops.object.sync_object_data_name)
assert obj.data.name == "mesh_Conflicting"
assert other.name != obj.data.name
other_after_collision = other.name

# Valid object names can exceed Blender's data-name limit once prefixed.
for name, operator in [
    ("A" * 62, bpy.ops.object.sync_object_data_name),
    ("猫" * 20, bpy.ops.object.auto_sync_object_data_name),
]:
    obj.name = name
    requested = prefs.prefix + obj.name
    sync(operator)
    assert obj.data.name.startswith(prefs.prefix)
    assert len(obj.data.name.encode("utf-8")) < len(requested.encode("utf-8"))
    assert other.name == other_after_collision

# The preference for shared meshes still takes precedence.
copy = obj.copy()
bpy.context.collection.objects.link(copy)
before = obj.data.name
prefs.multi_user_behavior = "NOTHING"
obj.name = "Shared"
sync(bpy.ops.object.sync_object_data_name)
assert obj.data.name == before

print("PASS: normal rename, real collision, ASCII and UTF-8 truncation, shared mesh")
