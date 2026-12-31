using System.Diagnostics;
using System.IO.Compression;
using System.Text.Encodings.Web;
using System.Text.Json;
using Rojson;

var folder = args.Length > 0 ? args[0] : "data";
var relaxed = new JsonSerializerOptions { Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping };

double Best(Func<object?> run)
{
    double lowest = double.MaxValue;
    var total = Stopwatch.StartNew();
    do
    {
        var watch = Stopwatch.StartNew();
        var result = run();
        lowest = Math.Min(lowest, watch.Elapsed.TotalMilliseconds);
        GC.KeepAlive(result);
    } while (total.ElapsedMilliseconds < 3000);
    return Math.Round(lowest, 1);
}

static object? ReadValue(ref Utf8JsonReader reader)
{
    switch (reader.TokenType)
    {
        case JsonTokenType.StartObject:
            var map = new Dictionary<string, object?>();
            while (reader.Read() && reader.TokenType != JsonTokenType.EndObject)
            {
                var name = reader.GetString()!;
                reader.Read();
                map[name] = ReadValue(ref reader);
            }
            return map;
        case JsonTokenType.StartArray:
            var list = new List<object?>();
            while (reader.Read() && reader.TokenType != JsonTokenType.EndArray) list.Add(ReadValue(ref reader));
            return list;
        case JsonTokenType.String: return reader.GetString();
        case JsonTokenType.Number: return reader.TryGetInt64(out var number) ? number : reader.GetDouble();
        case JsonTokenType.True: return true;
        case JsonTokenType.False: return false;
        default: return null;
    }
}

static object? Parse(byte[] json)
{
    var reader = new Utf8JsonReader(json);
    reader.Read();
    return ReadValue(ref reader);
}

static byte[] Pack(byte[] data)
{
    using var output = new MemoryStream();
    using (var stream = new ZLibStream(output, CompressionLevel.Optimal)) stream.Write(data);
    return output.ToArray();
}

static byte[] Unpack(byte[] data)
{
    using var output = new MemoryStream();
    using (var stream = new ZLibStream(new MemoryStream(data), CompressionMode.Decompress)) stream.CopyTo(output);
    return output.ToArray();
}

List<Dictionary<string, object?>> Measure(object? value)
{
    byte[] json = JsonSerializer.SerializeToUtf8Bytes(value, relaxed), packed = Pack(json);
    var open = new RojsonOptions { Compress = false };
    var oneField = new RojsonOptions { Fields = ["id"] };
    byte[] plain = RojsonSerializer.Serialize(value, open), rojson = RojsonSerializer.Serialize(value);
    if (!JsonSerializer.SerializeToUtf8Bytes(RojsonSerializer.Deserialize(rojson), relaxed).AsSpan().SequenceEqual(json))
        throw new InvalidOperationException("the data changed");
    Dictionary<string, object?> Row(string format, string? variant, int bytes, double? write, double read)
    {
        var row = new Dictionary<string, object?> { ["format"] = format };
        if (variant != null) row["variant"] = variant;
        row["bytes"] = bytes;
        row["write"] = write;
        row["read"] = read;
        return row;
    }
    return
    [
        Row("JSON", null, json.Length, Best(() => JsonSerializer.SerializeToUtf8Bytes(value, relaxed)), Best(() => Parse(json))),
        Row("JSON + zlib", null, packed.Length, Best(() => Pack(JsonSerializer.SerializeToUtf8Bytes(value, relaxed))), Best(() => Parse(Unpack(packed)))),
        Row("ROJSON", "uncompressed", plain.Length, Best(() => RojsonSerializer.Serialize(value, open)), Best(() => RojsonSerializer.Deserialize(plain))),
        Row("ROJSON", null, rojson.Length, Best(() => RojsonSerializer.Serialize(value)), Best(() => RojsonSerializer.Deserialize(rojson))),
        Row("ROJSON", "one-field", rojson.Length, null, Best(() => RojsonSerializer.Deserialize(rojson, oneField))),
    ];
}

var results = new Dictionary<string, object?>();
foreach (var name in new[] { "flat", "orders" }) results[name] = Measure(Parse(File.ReadAllBytes($"{folder}/{name}.json")));
Console.WriteLine(JsonSerializer.Serialize(results));
