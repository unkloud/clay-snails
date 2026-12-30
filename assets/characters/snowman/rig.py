"""Rig hook for the Snowman.  Loaded by scripts/build_assets.py after the mesh is built."""
from rig_snowman import build_rig as _build_rig


def build_rig(spec, coll, root, asset_id):
    return _build_rig(spec, coll, root, asset_id)
