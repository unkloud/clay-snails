"""Rig hook for Snanta.  Loaded by scripts/build_assets.py after the mesh is built."""
from rig_snails import build_snanta_rig


def build_rig(spec, coll, root, asset_id):
    return build_snanta_rig(spec, coll, root, asset_id)
