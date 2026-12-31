"""Synthetic data for the benchmarks. The same seed always gives the same data."""
import json
import math
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

LETTERS = "abcdefghijklmnopqrstuvwxyz"
OCCUPATIONS = ["IT", "Administration", "Construction", "Marketing", "Engineering"]
CITIES = [("Austin", "TX"), ("Portland", "OR"), ("Denver", "CO"), ("Miami", "FL"), ("Chicago", "IL")]


def flat(count=100_000):
    r = random.Random(1)
    rows = []
    for i in range(count):
        name = "".join(r.choices(LETTERS, k=r.randint(4, 12)))
        rows.append({
            "id": 100_000 + i,
            "name": name.title(),
            "email": f"{name}{r.randint(1, 999)}@example.com",
            "age": r.randint(18, 80),
            "occupation": r.choice(OCCUPATIONS),
            "salary": round(r.uniform(1500, 30000), 2),
            "created_at": 1_760_000_000 + i * 37 + r.randint(0, 30),
            "manager": None if r.random() < 0.2 else r.randint(1, 5000),
        })
    return rows


def orders(count=30_000):
    r = random.Random(3)
    time = datetime(2026, 1, 1)
    products = [(f"SKU-{i:04}", round(r.uniform(5, 900), 2)) for i in range(300)]
    rows = []
    for i in range(count):
        time += timedelta(seconds=r.randint(1, 400))
        city, state = r.choice(CITIES)
        name = "".join(r.choices(LETTERS, k=r.randint(5, 12))).title()
        items = []
        for _ in range(r.randint(1, 5)):
            sku, price = r.choice(products)
            items.append({"sku": sku, "quantity": r.randint(1, 9), "price": price})
        order = {
            "id": 5000 + i,
            "created_at": time.isoformat() + "Z",
            "customer": {"name": name, "city": city, "state": state},
            "items": items,
            "paid": r.random() < 0.8,
        }
        if r.random() < 0.2:
            order["coupon"] = r.choice(["WELCOME10", "SHIPPING"])
        rows.append(order)
    return rows


def shapes():
    """Smaller data sets with different shapes, including some that suit columns badly."""
    r = random.Random(9)
    word = lambda size: "".join(r.choices(LETTERS, k=size))
    vocabulary = [word(r.randint(2, 9)) for _ in range(3000)]
    sentence = lambda size: " ".join(r.choice(vocabulary) for _ in range(size))
    uuid = lambda: "%08x-%04x-4%03x-a%03x-%012x" % tuple(r.getrandbits(n) for n in (32, 16, 12, 12, 48))
    date = lambda: "2026-%02d-%02dT%02d:%02d:%02d" % (
        r.randint(1, 12), r.randint(1, 28), r.randint(0, 23), r.randint(0, 59), r.randint(0, 59))
    fraction = lambda: "" if r.random() < 0.1 else ".%06d" % r.randrange(10**6)
    point = lambda: [round(-46 + r.random(), 6), round(-23 + r.random(), 6)]
    person = lambda: {"name": word(7), "age": r.randint(18, 80)}
    return {
        "small-record": {"id": 1, "name": "Kelly", "active": True},
        "api-response": {"page": 1, "total": 812, "data": [
            {"id": r.randint(1, 10**6), "name": word(8), "email": word(8) + "@example.com", "active": r.random() < 0.5}
            for _ in range(10)]},
        "nested-settings": {word(6): {word(5): {word(4): r.randint(0, 99) for _ in range(4)} for _ in range(5)}
                            for _ in range(10)},
        "id-map": {f"u{r.randint(1, 10**8)}": person() for _ in range(50_000)},
        "unique-keys": [{f"k{i}": i} for i in range(8000)],
        "sparse-rows": [{f"c{r.randrange(500)}": r.randint(0, 999) for _ in range(6)} for _ in range(5000)],
        "geojson": {"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"id": i},
             "geometry": {"type": "Polygon", "coordinates": [[point() for _ in range(20)]]}} for i in range(1000)]},
        "time-series": [{"t": 1.76e9 + i * 0.5, "v": round(20 + 5 * math.sin(i / 300) + r.gauss(0, 0.05), 3)}
                        for i in range(50_000)],
        "random-numbers": [r.random() for _ in range(50_000)],
        "long-text": [{"id": i, "body": sentence(120)} for i in range(2000)],
        "uuids": [{"id": uuid()} for _ in range(20_000)],
        "dates": [{"at": date() + fraction()} for _ in range(20_000)],
        "access-log": [
            {"ip": f"10.0.{r.randrange(20)}.{r.randrange(255)}", "route": "/api/v1/" + r.choice(vocabulary[:40]),
             "status": r.choice([200] * 9 + [404, 500]), "ms": int(r.expovariate(0.02)),
             "url": f"https://example.com/p/{i}?ref={word(4)}"} for i in range(20_000)],
        "mixed-list": [r.choice([1, "a", None, [1, 2], {"x": word(3)}, 2.5]) for _ in range(20_000)],
    }


def small():
    samples = json.loads((Path(__file__).parent / "samples.json").read_text("utf-8"))
    return {
        "record": {"id": 123, "name": "Kelly", "age": 25, "active": True},
        "response": {"ok": True, "items": [{"id": i, "name": f"n{i}", "value": i * 1.5} for i in range(10)]},
        **samples,
    }


DATASETS = {"flat": flat, "orders": orders}

if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "data")
    folder.mkdir(parents=True, exist_ok=True)
    for name, make in DATASETS.items():
        (folder / f"{name}.json").write_text(json.dumps(make(), separators=(",", ":")), "utf-8")
