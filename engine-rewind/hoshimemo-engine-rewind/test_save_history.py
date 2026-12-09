import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine_lab import RewindStore
from save_history import SaveHistory, ENTRY


def phase(game, read):
    db = RewindStore(":memory:", count_limit=None)
    archive = SaveHistory(db, game)
    one, two = [game / "save" / f"s{i:03}.bin" for i in (1,2)]
    data = bytes(range(256)) * 100
    rows = struct.pack("<100I", 1, *([0]*99))
    meta = rows + ENTRY.pack(1,"第一句".encode("utf-16le"))
    if not read:
        for path, marker in ((one,b"A"),(two,b"B")):
            db.put(1,data)
            archive.before[path] = None
            path.write_bytes(marker)
            archive.save(path,meta)
        assert db.db.execute("select count(*) from archive.blocks").fetchone()[0] == db.db.execute("select count(*) from main.blocks").fetchone()[0]
    else:
        assert archive.load(one) == meta and db.get(1) == data
        archive.before[one] = archive.fingerprint(one)
        one.write_bytes(b"C")
        db.put(1,b"new")
        archive.save(one,meta)
        assert archive.load(two) == meta and db.get(1) == data
        assert archive.load(one) == meta and db.get(1) == b"new"
        one.write_bytes(b"unrelated")
        assert archive.load(one) == bytes(400) and not db.exists(1)
        with db.db:
            archive.drop(str(one.relative_to(game)))
            archive.drop(str(two.relative_to(game)))
        assert db.db.execute("select count(*) from archive.blocks").fetchone()[0] == 0
    db.close()


if __name__ == "__main__":
    if len(sys.argv)>1:
        phase(Path(sys.argv[1]).resolve(),sys.argv[2]=="load")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp)
            (game/".rwbench").mkdir()
            (game/"save").mkdir()
            for step in ("save","load"):
                subprocess.run([sys.executable,__file__,tmp,step],check=True)
        print("Cross-process restore, row bindings, overwrite, sharing, mismatch and deletion passed")
