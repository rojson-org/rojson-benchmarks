import { readFileSync } from "node:fs";
import { deflateSync, inflateSync } from "node:zlib";
import { deepStrictEqual } from "node:assert";
import ROJSON from "../../rojson/packages/javascript/rojson.mjs";

const folder = process.argv[2] ?? "data";

function best(run) {
  let lowest = Infinity;
  const end = performance.now() + 2000;
  do {
    const start = performance.now();
    run();
    lowest = Math.min(lowest, performance.now() - start);
  } while (performance.now() < end);
  return Number(lowest.toFixed(1));
}

function measure(value) {
  const toJson = () => Buffer.from(JSON.stringify(value));
  const json = toJson(), packed = deflateSync(json);
  const plain = ROJSON.stringify(value, null, { compress: false }), rojson = ROJSON.stringify(value);
  deepStrictEqual(ROJSON.parse(rojson), value);
  return [
    { format: "JSON", bytes: json.length, write: best(toJson), read: best(() => JSON.parse(json.toString())) },
    {
      format: "JSON + zlib", bytes: packed.length,
      write: best(() => deflateSync(toJson())), read: best(() => JSON.parse(inflateSync(packed).toString())),
    },
    {
      format: "ROJSON", variant: "uncompressed", bytes: plain.length,
      write: best(() => ROJSON.stringify(value, null, { compress: false })), read: best(() => ROJSON.parse(plain)),
    },
    { format: "ROJSON", bytes: rojson.length, write: best(() => ROJSON.stringify(value)), read: best(() => ROJSON.parse(rojson)) },
    {
      format: "ROJSON", variant: "one-field", bytes: rojson.length,
      write: null, read: best(() => ROJSON.parse(rojson, null, { fields: ["id"] })),
    },
  ];
}

const results = {};
for (const name of ["flat", "orders"]) results[name] = measure(JSON.parse(readFileSync(`${folder}/${name}.json`, "utf8")));
console.log(JSON.stringify(results));
