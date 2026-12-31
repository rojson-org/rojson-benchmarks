# ROJSON benchmarks

These programs measure the size and the time of ROJSON and of other formats. The [performance page](https://rojson.org/performance) shows the results, which are in [results.json](results.json).

## Data

All the data is synthetic and comes from `data.py`. The same seed always gives the same data.

| Name | Content |
|---|---|
| `flat` | 100,000 records with 8 fields |
| `orders` | 30,000 orders, each with a customer and up to 5 items |
| `shapes` | 14 smaller sets with different shapes. Some of them suit columns badly |
| `small` | 7 single documents |

Names are random letters, which compress less than real names. Cities, products and prices repeat, as they do in a real system.

## Run

The programs use the libraries from the [rojson](https://github.com/rojson-org/rojson) repository. Clone the two side by side:

```
git clone https://github.com/rojson-org/rojson
git clone https://github.com/rojson-org/rojson-benchmarks
cd rojson-benchmarks
```

Python 3.10 or later creates the data and measures the largest number of formats:

```
pip install -r requirements.txt
mkdir -p results
python data.py
python python_formats.py flat > results/python-flat.json
python python_formats.py orders > results/python-orders.json
python python_formats.py shapes > results/shapes.json
python python_formats.py small > results/small.json
```

`requirements.txt` installs the published ROJSON library. To measure the cloned one, run `pip install ../rojson/packages/python`, which needs Rust.

The other languages use the cloned libraries:

```
node javascript/bench.mjs > results/javascript.json
dotnet run -c Release --project dotnet > results/dotnet.json
php php/bench.php > results/php.json
```

PHP measures the native extension only when it is loaded. These commands build an image with it and measure:

```
docker build --build-arg PHP_VERSION=8.5 -t rojson-php:8.5 -f ../rojson/packages/php-ext/docker/Dockerfile ../rojson
docker run --rm -v "$PWD:/bench:ro" -e ROJSON_PHP=/rojson/packages/php --entrypoint php rojson-php:8.5 /bench/php/bench.php /bench/data > results/php.json
```

Java needs three files of [Jackson 2.18](https://central.sonatype.com/namespace/com.fasterxml.jackson.core) in `java/lib`: `jackson-core`, `jackson-databind` and `jackson-annotations`.

```
javac -d java/bin -cp "java/lib/*" ../rojson/packages/java/src/main/java/org/rojson/*.java java/Bench.java
java -Xmx4g -cp "java/bin:java/lib/*" Bench > results/java.json
```

`python merge.py` joins everything into `results.json`. Run one program at a time, on a computer that is doing nothing else.

## How it measures

- Each time is the lowest of several runs, in milliseconds. In `small`, it is in microseconds.
- `write` goes from the objects of the language to bytes, and `read` goes back to objects.
- In Python the garbage collector is off during the measurement, as in `timeit`.
- zlib uses level 6 and zstd uses level 3. ROJSON in Python, Rust and the PHP extension compresses with `libdeflate`.
- JSON opens as maps and lists. In .NET, a short reader over `Utf8JsonReader` builds them, because `System.Text.Json` returns its own `JsonElement` type.
- Arrow and Parquet start from Python objects and return to them. Programs that already keep columns in memory do not need that conversion, and their times are lower.
- Protobuf, Avro and FlatBuffers are not included because they need a schema first.

Times change from one computer to another. Sizes do not, if the versions are the same.

If you find a mistake or an unfair comparison, please [open an issue](https://github.com/rojson-org/rojson-benchmarks/issues).

## License

[MIT](LICENSE)
