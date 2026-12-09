"""Experimental content-addressed store for serialized FVP rewind snapshots."""

import hashlib
import sqlite3
import zlib
from collections import Counter


GEAR = tuple(int.from_bytes(hashlib.sha256(bytes([byte])).digest()[:4], "little") for byte in range(256))


def chunks(data):
    start = 0
    rolling = 0
    for offset, byte in enumerate(data, 1):
        rolling = ((rolling << 1) + GEAR[byte]) & 0xFFFFFFFF
        size = offset - start
        if size >= 16384 or (size >= 2048 and rolling & 8191 == 0):
            yield data[start:offset]
            start = offset
            rolling = 0
    if start < len(data):
        yield data[start:]


class RewindStore:
    def __init__(self, path, count_limit=64, byte_limit=32 * 1024 * 1024):
        if (count_limit is not None and not 1 <= count_limit <= 64) or byte_limit < 32 * 1024:
            raise ValueError("Invalid rewind limits")
        self.count_limit = count_limit
        self.byte_limit = byte_limit
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA page_size = 1024")
        self.db.execute("PRAGMA auto_vacuum = FULL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS blocks (
                digest BLOB PRIMARY KEY, data BLOB NOT NULL, refs INTEGER NOT NULL
            ) WITHOUT ROWID;
            CREATE TABLE IF NOT EXISTS points (
                id INTEGER PRIMARY KEY AUTOINCREMENT, slot INTEGER UNIQUE NOT NULL,
                layout BLOB NOT NULL, size INTEGER NOT NULL, digest BLOB NOT NULL
            );
            CREATE TABLE IF NOT EXISTS anchors (
                slot INTEGER PRIMARY KEY, point INTEGER NOT NULL, digest BLOB NOT NULL
            );
        """)
        with self.db:
            self.trim()

    @staticmethod
    def block_keys(layout):
        return (layout[i:i + 32] for i in range(0, len(layout), 32))

    def remove(self, point, layout):
        for digest, count in Counter(self.block_keys(layout)).items():
            self.db.execute("UPDATE blocks SET refs=refs-? WHERE digest=?", (count, digest))
        self.db.execute("DELETE FROM blocks WHERE refs=0")
        self.db.execute("DELETE FROM points WHERE id=?", (point,))
        self.db.execute("DELETE FROM anchors WHERE point=?", (point,))

    def stats(self):
        points, native, layouts = self.db.execute(
            "SELECT count(*), coalesce(sum(size),0), coalesce(sum(length(layout)+48),0) FROM points"
        ).fetchone()
        blocks, payload = self.db.execute(
            "SELECT count(*), coalesce(sum(length(data)+40),0) FROM blocks"
        ).fetchone()
        return dict(points=points, native_bytes=native, blocks=blocks, payload_bytes=payload + layouts)

    def trim(self):
        while True:
            stats = self.stats()
            pages, = self.db.execute("PRAGMA page_count").fetchone()
            reusable, = self.db.execute("PRAGMA freelist_count").fetchone()
            page_size, = self.db.execute("PRAGMA page_size").fetchone()
            if not stats["points"] or ((self.count_limit is None or stats["points"] <= self.count_limit) and
                    max((pages - reusable) * page_size, stats["payload_bytes"]) + (384 * stats["points"] if self.count_limit is None else 0) <= self.byte_limit):
                break
            oldest = self.db.execute("SELECT id,layout FROM points ORDER BY id LIMIT 1").fetchone()
            self.remove(*oldest)

    def put(self, slot, snapshot):
        if not snapshot or not (0 < slot <= 0xffffffff if self.count_limit is None else 600 <= slot <= 663):
            raise ValueError("Only native rewind slots accept snapshots")
        data = {}
        layout = []
        for block in chunks(snapshot):
            key = hashlib.sha256(block).digest()
            layout.append(key)
            data.setdefault(key, block)
        with self.db:
            replaced = self.db.execute("SELECT id,layout FROM points WHERE slot=?", (slot,)).fetchone()
            for key, count in Counter(layout).items():
                present = self.db.execute("UPDATE blocks SET refs=refs+? WHERE digest=?", (count, key))
                if not present.rowcount:
                    raw = data[key]
                    encoded = zlib.compress(raw, 1)
                    stored = b'z' + encoded if len(encoded) < len(raw) else b'r' + raw
                    self.db.execute("INSERT INTO blocks VALUES (?,?,?)", (key, stored, count))
            if replaced:
                self.remove(*replaced)
            point = self.db.execute("INSERT INTO points(slot,layout,size,digest) VALUES (?,?,?,?)",
                                    (slot, b''.join(layout), len(snapshot), hashlib.sha256(snapshot).digest())).lastrowid
            self.trim()
        return point if self.exists(slot) else None

    def exists(self, slot):
        return self.db.execute("SELECT 1 FROM points WHERE slot=?", (slot,)).fetchone() is not None

    def size(self, slot):
        row = self.db.execute("SELECT size FROM points WHERE slot=?", (slot,)).fetchone()
        return row[0] if row else None

    def live_slots(self):
        return {slot for slot, in self.db.execute("SELECT slot FROM points")}

    def get(self, slot):
        row = self.db.execute("SELECT layout,size,digest FROM points WHERE slot=?", (slot,)).fetchone()
        if row is None:
            return None
        layout, size, digest = row
        result = bytearray()
        cache = {}
        for key in self.block_keys(layout):
            if key not in cache:
                stored, = self.db.execute("SELECT data FROM blocks WHERE digest=?", (key,)).fetchone()
                cache[key] = zlib.decompress(stored[1:]) if stored[:1] == b'z' else stored[1:]
            result.extend(cache[key])
        if len(result) != size or hashlib.sha256(result).digest() != digest:
            raise ValueError("Restored rewind snapshot does not match its digest")
        return bytes(result)

    def discard(self, slot):
        with self.db:
            old = self.db.execute("SELECT id,layout FROM points WHERE slot=?", (slot,)).fetchone()
            if old:
                self.remove(*old)

    def associate_save(self, slot, digest):
        with self.db:
            latest, = self.db.execute("SELECT max(id) FROM points").fetchone()
            if latest is not None:
                self.db.execute("INSERT OR REPLACE INTO anchors VALUES (?,?,?)", (slot, latest, digest))

    def save_point(self, slot, digest):
        row = self.db.execute("SELECT point FROM anchors WHERE slot=? AND digest=?", (slot, digest)).fetchone()
        return row[0] if row else None

    def close(self):
        self.db.close()
