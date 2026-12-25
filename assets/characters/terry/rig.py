"""Rig hook for Terry.  Loaded by scripts/build_assets.py after the mesh is built."""
from rig_snails import build_snail_rig


def build_rig(spec, coll, root, asset_id):
    return build_snail_rig(spec, coll, root, asset_id)
