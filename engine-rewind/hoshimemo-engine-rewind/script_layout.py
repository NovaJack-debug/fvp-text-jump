"""Verified HCB metadata and hook-dependent bytecode ranges."""
import hashlib

LAYOUTS = {
    ".Hoshimemo_HD.hcb": (4616534, ((324670, 327016), (524921, 526710), (4616534, 4618610)),
        "280ef8a70cb9be7187db6d01391b38e3b97f6d8628fbe55a085b5851d9192da7"),
    ".HoshimemoEH_HD.hcb": (1789739, ((346296, 348642), (548346, 550135), (1789739, 1791802)),
        "93b7424b3a56f871b83e5833a92af4c01bb219e84d5998db1499d9695895c2c6"),
    ".iroseka.hcb": (4273221, ((238339, 240692), (429583, 431372), (4273221, 4275282)),
        "81be8dadfc0ccce2e0744ac0c0474176c4466a7f1516315acbc599e54b3001c6"),
    ".irohika.hcb": (3687839, ((279650, 282030), (496663, 498452), (3687839, 3689900)),
        "aad57dd538f5e96169153d17238526dfd579d9af58c2e03b90809ade42df81f6"),
    ".akaseka.hcb": (1407134, ((299998, 302630), (498789, 500578), (1407134, 1409193)),
        "5d4c233e10a08725c659b8dc9bdab860c7968c71846b0400efcb417c7c5a32cd"),
}


def accepts_script(path, name, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() == expected:
        return True
    layout = LAYOUTS.get(name)
    if not layout:
        return False
    boundary, ranges, signature = layout
    if int.from_bytes(raw[:4], "little") != boundary or len(raw) < ranges[-1][1]:
        return False
    return hashlib.sha256(b"".join(raw[a:b] for a, b in ranges)).hexdigest() == signature
