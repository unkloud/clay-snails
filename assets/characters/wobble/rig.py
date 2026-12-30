"""Rig hook for Wobble.  Loaded by scripts/build_assets.py after the mesh is built."""
from rig_wobble import build_wobble_rig


def build_rig(spec, coll, root, asset_id):
    return build_wobble_rig(spec, coll, root, asset_id)
