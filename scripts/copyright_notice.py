"""Copyright / IP metadata embedded into the clay-snails .blend files.

The canonical human-readable notice lives in ../COPYRIGHT.md, which ships
inside this repository.  This module keeps the short machine-readable version
in one place so generated scenes, assets and roots all carry the same
ownership + no-commercial-use terms.
"""
import bpy

COPYRIGHT_YEAR = "2026"
AUTHOR = "ew (Longmarch)"
COPYRIGHT_LINE = f"Copyright (c) {COPYRIGHT_YEAR} {AUTHOR}. All rights reserved."
COPYRIGHT_LINE_ZH = f"版权所有 (c) {COPYRIGHT_YEAR} {AUTHOR}。保留所有权利。"
IP_OWNER = AUTHOR
LICENSE_NAME = "All Rights Reserved - Non-Commercial Use Only (written permission required for any commercial use)"
COMMERCIAL_USE = "Prohibited without prior written permission from the author"
SOURCE_URL = "clay-snails/COPYRIGHT.md"

COPYRIGHT_TEXT = f"""\
{COPYRIGHT_LINE}
{COPYRIGHT_LINE_ZH}

All intellectual property in this file and its contents -- including the
Snanta, Terry, Pedro, Wobble, Pip, Snowman, Shadow (the dark snowman twin) and Coda (the clay octopus) characters, their names, likenesses, models, meshes,
rigs, materials, procedural scripts, renders, animations and stories (including
the Coda piano demo short "Coda's Lemon Waltz", its music and audio) -- is
owned by {AUTHOR}. The clay-snails project is publicly visible for viewing and
non-commercial reference only; public visibility is not a licence.

WITHOUT THE AUTHOR'S PRIOR WRITTEN PERMISSION, YOU MAY NOT USE ANY PART OF
THIS WORK FOR ANY COMMERCIAL PURPOSE, including selling, licensing, paid
products or services, advertising, sponsorship, crowdfunding, commercial
distribution, merchandise, or inclusion in a commercial product or asset
library. You may not claim authorship, misrepresent the origin of the work,
or remove this notice. Non-commercial use must credit "{AUTHOR}" with a link
or reference to the clay-snails project and retain this notice.

For commercial licensing or any other permission, contact the author through
the repository owner before use. See {SOURCE_URL} for the full notice.

{COPYRIGHT_LINE_ZH}
本文件及其内容（包括 Snanta、Terry、Pedro、Wobble、Pip、Snowman、Shadow（暗黑雪人分身）、Coda（黏土钢琴章鱼）角色及其名称、形象、模型、网格、
骨架、材质、程序化脚本、渲染图、动画与故事（包括 Coda 弹钢琴短片《Coda's Lemon Waltz》及其音乐与音轨）的全部知识产权归 {AUTHOR} 所有。
本仓库公开可见，仅供浏览和非商业参考，公开可见不构成授权。
未经作者事先书面许可，不得将本作品的任何部分用于任何商业目的（包括销售、
授权、付费产品/服务、广告、赞助、众筹、商业发行、周边商品，或纳入商业产品或
商业素材库）；不得冒充作者、歪曲来源或移除本声明。非商业使用须注明作者
"{AUTHOR}" 并保留本声明。如需商业授权或其他许可，请先通过仓库所有者联系作者。
完整声明见 {SOURCE_URL}。
"""


def stamp_props(target, asset_id=None):
    """Set the same copyright metadata on a Blender ID (scene, object, ...)."""
    target["copyright"] = COPYRIGHT_LINE
    target["copyright_year"] = COPYRIGHT_YEAR
    target["author"] = AUTHOR
    target["ip_owner"] = IP_OWNER
    target["license"] = LICENSE_NAME
    target["commercial_use"] = COMMERCIAL_USE
    target["copyright_notice"] = SOURCE_URL
    if asset_id:
        target["asset_id"] = asset_id


def stamp_scene(scene, asset_id=None):
    stamp_props(scene, asset_id)
    text = bpy.data.texts.get("COPYRIGHT")
    if text is None:
        text = bpy.data.texts.new("COPYRIGHT")
    text.clear()
    text.write(COPYRIGHT_TEXT)
    text.use_fake_user = True
    return text


def stamp_root(root, asset_id=None):
    if root is not None:
        stamp_props(root, asset_id)


def stamp_collection(coll, asset_id=None):
    """Stamp objects, their mesh data and materials in a built asset collection."""
    for obj in coll.all_objects:
        stamp_props(obj, asset_id)
        if obj.data is not None:
            stamp_props(obj.data, asset_id)
        for slot in obj.material_slots:
            if slot.material is not None:
                stamp_props(slot.material, asset_id)
