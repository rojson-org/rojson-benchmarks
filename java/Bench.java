import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Callable;
import java.util.zip.DeflaterOutputStream;
import java.util.zip.Inflater;
import org.rojson.Rojson;

public class Bench {
    static final ObjectMapper JSON = new ObjectMapper();
    static Object kept;

    static double best(Callable<Object> run) throws Exception {
        long lowest = Long.MAX_VALUE, end = System.nanoTime() + 3_000_000_000L;
        do {
            long start = System.nanoTime();
            kept = run.call();
            lowest = Math.min(lowest, System.nanoTime() - start);
        } while (System.nanoTime() < end);
        return Math.round(lowest / 1e5) / 10.0;
    }

    static byte[] pack(byte[] data) throws Exception {
        var out = new ByteArrayOutputStream();
        try (var stream = new DeflaterOutputStream(out)) {
            stream.write(data);
        }
        return out.toByteArray();
    }

    static byte[] unpack(byte[] data, int size) throws Exception {
        var inflater = new Inflater();
        inflater.setInput(data);
        byte[] out = new byte[size];
        for (int at = 0; at < size;) at += inflater.inflate(out, at, size - at);
        inflater.end();
        return out;
    }

    static Map<String, Object> row(String format, String variant, int bytes, Double write, double read) {
        var row = new LinkedHashMap<String, Object>();
        row.put("format", format);
        if (variant != null) row.put("variant", variant);
        row.put("bytes", bytes);
        row.put("write", write);
        row.put("read", read);
        return row;
    }

    static List<Object> measure(Object value) throws Exception {
        byte[] json = JSON.writeValueAsBytes(value), packed = pack(json);
        byte[] plain = Rojson.encode(value, false), rojson = Rojson.encode(value);
        if (!JSON.valueToTree(Rojson.decode(rojson)).toString().equals(JSON.valueToTree(value).toString())) {
            throw new IllegalStateException("the data changed");
        }
        var rows = new ArrayList<Object>();
        rows.add(row("JSON", null, json.length, best(() -> JSON.writeValueAsBytes(value)), best(() -> JSON.readValue(json, Object.class))));
        rows.add(row("JSON + zlib", null, packed.length, best(() -> pack(JSON.writeValueAsBytes(value))),
            best(() -> JSON.readValue(unpack(packed, json.length), Object.class))));
        rows.add(row("ROJSON", "uncompressed", plain.length, best(() -> Rojson.encode(value, false)), best(() -> Rojson.decode(plain))));
        rows.add(row("ROJSON", null, rojson.length, best(() -> Rojson.encode(value)), best(() -> Rojson.decode(rojson))));
        rows.add(row("ROJSON", "one-field", rojson.length, null, best(() -> Rojson.reader().fields("id").decode(rojson))));
        return rows;
    }

    public static void main(String[] args) throws Exception {
        String folder = args.length > 0 ? args[0] : "data";
        var results = new LinkedHashMap<String, Object>();
        for (String name : List.of("flat", "orders")) {
            results.put(name, measure(JSON.readValue(new File(folder, name + ".json"), Object.class)));
        }
        System.out.println(JSON.writeValueAsString(results));
    }
}
