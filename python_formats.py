"""Size and time of each format in Python. Prints the results as JSON.

python python_formats.py flat | orders | shapes | small
"""
import gc
import io
import json
import sys
import time
import zlib

import cbor2
import msgpack
import msgspec
import orjson
import ormsgpack
import pyarrow as pa
import pyarrow.parquet as pq
import rojson
import zstandard

import data

zstd, unzstd = zstandard.ZstdCompressor(3).compress, zstandard.ZstdDecompressor().decompress


def pack(value):
    return zlib.compress(value, 6)


def arrow(rows, compression=None):
    table, out = pa.Table.from_pylist(rows), io.BytesIO()
    with pa.ipc.new_stream(out, table.schema, options=pa.ipc.IpcWriteOptions(compression=compression)) as writer:
        writer.write_table(table)
    return out.getvalue()


def from_arrow(value):
    return pa.ipc.open_stream(value).read_all().to_pylist()


def parquet(rows):
    out = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(rows), out, compression="zstd")
    return out.getvalue()


def plain(value):
    return rojson.dumps(value, compress=False)


LARGE = [
    ("json", None, lambda x: json.dumps(x, separators=(",", ":"), ensure_ascii=False).encode(), json.loads),
    ("orjson", None, orjson.dumps, orjson.loads),
    ("msgspec (JSON)", None, msgspec.json.encode, msgspec.json.decode),
    ("msgpack", None, msgpack.packb, msgpack.unpackb),
    ("ormsgpack", None, ormsgpack.packb, ormsgpack.unpackb),
    ("cbor2", None, cbor2.dumps, cbor2.loads),
    ("Arrow IPC", None, arrow, from_arrow),
    ("rojson", "uncompressed", plain, rojson.loads),
    ("orjson + zlib", None, lambda x: pack(orjson.dumps(x)), lambda b: orjson.loads(zlib.decompress(b))),
    ("orjson + zstd", None, lambda x: zstd(orjson.dumps(x)), lambda b: orjson.loads(unzstd(b))),
    ("ormsgpack + zstd", None, lambda x: zstd(ormsgpack.packb(x)), lambda b: ormsgpack.unpackb(unzstd(b))),
    ("Arrow IPC + zstd", None, lambda x: arrow(x, "zstd"), from_arrow),
    ("Parquet + zstd", None, parquet, lambda b: pq.read_table(io.BytesIO(b)).to_pylist()),
    ("rojson", None, rojson.dumps, rojson.loads),
]
SMALL = [x for x in LARGE if (x[0], x[1]) in {
    ("orjson", None), ("ormsgpack", None), ("rojson", "uncompressed"), ("orjson + zlib", None), ("rojson", None)}]


def best(function, value, budget, scale, digits):
    """Lowest time of several runs. Short functions run many times per measurement."""
    repeat, lowest, end = 1, float("inf"), time.perf_counter() + budget
    while True:
        start = time.perf_counter()
        for _ in range(repeat):
            function(value)
        spent = time.perf_counter() - start
        if spent < 0.002:
            repeat *= 2
            continue
        lowest = min(lowest, spent / repeat)
        if time.perf_counter() > end:
            return round(lowest * scale, digits)


def measure(value, formats, budget, scale, digits):
    rows = []
    for name, variant, write, read in formats:
        content = write(value)
        if name not in ("Arrow IPC", "Arrow IPC + zstd", "Parquet + zstd"):
            assert read(content) == value, name
        row = {"format": name, "variant": variant, "bytes": len(content)}
        row["write"] = best(write, value, budget, scale, digits)
        row["read"] = best(read, content, budget, scale, digits)
        rows.append({key: x for key, x in row.items() if key != "variant" or x})
    return rows


def sizes():
    rows = []
    for name, value in data.shapes().items():
        content = rojson.dumps(value)
        assert rojson.loads(content) == value, name
        rows.append({"id": name, "json": len(pack(orjson.dumps(value))), "rojson": len(content)})
    return sorted(rows, key=lambda x: x["rojson"] / x["json"])


if __name__ == "__main__":
    what = sys.argv[1]
    gc.disable()
    if what == "shapes":
        result = sizes()
    elif what == "small":
        result = {name: measure(value, SMALL, 0.15, 1e6, 2) for name, value in data.small().items()}
    else:
        result = measure(data.DATASETS[what](), LARGE, 1.2, 1e3, 1)
    print(json.dumps(result))
