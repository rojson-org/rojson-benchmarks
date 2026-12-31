<?php

declare(strict_types=1);

use Rojson\Decoder;
use Rojson\Encoder;

ini_set('memory_limit', '4G');
$library = getenv('ROJSON_PHP') ?: __DIR__ . '/../../rojson/packages/php';
spl_autoload_register(fn (string $class) => require "$library/src/" . substr($class, 7) . '.php');
$folder = $argv[1] ?? 'data';

function best(callable $run): float
{
    $lowest = INF;
    $end = hrtime(true) + 2e9;
    do {
        $start = hrtime(true);
        $result = $run();
        $lowest = min($lowest, hrtime(true) - $start);
        unset($result);
    } while (hrtime(true) < $end);
    return round($lowest / 1e6, 2);
}

function measure(array $value): array
{
    $flags = JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES;
    $json = json_encode($value, $flags);
    $packed = gzcompress($json);
    $rows = [
        ['format' => 'JSON', 'bytes' => strlen($json),
            'write' => best(fn () => json_encode($value, $flags)), 'read' => best(fn () => json_decode($json, true))],
        ['format' => 'JSON + zlib', 'bytes' => strlen($packed),
            'write' => best(fn () => gzcompress(json_encode($value, $flags))),
            'read' => best(fn () => json_decode(gzuncompress($packed), true))],
    ];
    if (extension_loaded('rojson')) {
        $plain = rojson_encode($value, false);
        $data = rojson_encode($value);
        assert(rojson_decode($data, true) === $value);
        $rows[] = ['format' => 'ROJSON', 'variant' => 'uncompressed', 'bytes' => strlen($plain),
            'write' => best(fn () => rojson_encode($value, false)), 'read' => best(fn () => rojson_decode($plain, true))];
        $rows[] = ['format' => 'ROJSON', 'bytes' => strlen($data),
            'write' => best(fn () => rojson_encode($value)), 'read' => best(fn () => rojson_decode($data, true))];
        $rows[] = ['format' => 'ROJSON', 'variant' => 'one-field', 'bytes' => strlen($data),
            'write' => null, 'read' => best(fn () => rojson_decode($data, true, ['id']))];
    }
    $data = Encoder::encode($value, true);
    $rows[] = ['format' => 'ROJSON', 'variant' => 'no-extension', 'bytes' => strlen($data),
        'write' => best(fn () => Encoder::encode($value, true)),
        'read' => best(fn () => Decoder::decode($data, true, null, null, null))];
    return $rows;
}

$results = [];
foreach (['flat', 'orders'] as $name) {
    $results[$name] = measure(json_decode(file_get_contents("$folder/$name.json"), true));
}
echo json_encode($results), "\n";
