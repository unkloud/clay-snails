"""Rig hook for Shadow, the dark snowman twin. Loaded by scripts/build_assets.py."""
from rig_snowman import build_rig as _build_rig


def build_rig(spec, coll, root, asset_id):
    return _build_rig(spec, coll, root, asset_id)
