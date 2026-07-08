<?php
require __DIR__ . '/config.php';
header('Content-Type: application/json');

$raw  = file_get_contents('php://input');
$data = json_decode($raw, true) ?: [];

check_secret($data);
check_rate_limit('validate');

$key        = strtoupper(trim($data['key']        ?? ''));
$machine_id = trim($data['machine_id'] ?? '');

if (!validate_key($key) || !validate_machine_id($machine_id)) {
    record_failed_attempt('validate');
    json_out(['status' => 'invalid']);
}

try {
    $stmt = db()->prepare("SELECT * FROM licenses WHERE license_key = ?");
    $stmt->execute([$key]);
    $row = $stmt->fetch();

    if (!$row) {
        record_failed_attempt('validate');
        json_out(['status' => 'invalid']);
    }

    if (!$row['is_active']) {
        json_out(['status' => 'banned']);
    }

    if ($row['machine_id'] !== $machine_id) {
        json_out(['status' => 'wrong_machine']);
    }

    $upd = db()->prepare("UPDATE licenses SET last_check = NOW() WHERE license_key = ?");
    $upd->execute([$key]);
    clear_rate_limit('validate');
    json_out(['status' => 'ok']);

} catch (Exception $e) {
    json_out(['status' => 'error'], 500);
}
