<?php
require __DIR__ . '/config.php';
header('Content-Type: application/json');

$raw  = file_get_contents('php://input');
$data = json_decode($raw, true) ?: [];

check_secret($data);
check_rate_limit('activate');

$key        = strtoupper(trim($data['key']        ?? ''));
$machine_id = trim($data['machine_id'] ?? '');

if (!validate_key($key) || !validate_machine_id($machine_id)) {
    record_failed_attempt('activate');
    json_out(['status' => 'invalid']);
}

try {
    $stmt = db()->prepare("SELECT * FROM licenses WHERE license_key = ?");
    $stmt->execute([$key]);
    $row = $stmt->fetch();

    if (!$row) {
        record_failed_attempt('activate');
        json_out(['status' => 'invalid']);
    }

    if (!$row['is_active']) {
        json_out(['status' => 'banned']);
    }

    // Ya activada en esta misma máquina → OK (reinstalación)
    if ($row['machine_id'] === $machine_id) {
        $upd = db()->prepare("UPDATE licenses SET last_check = NOW() WHERE license_key = ?");
        $upd->execute([$key]);
        clear_rate_limit('activate');
        json_out(['status' => 'already_mine']);
    }

    // Ya vinculada a otra máquina
    if (!empty($row['machine_id'])) {
        record_failed_attempt('activate');
        json_out(['status' => 'already_bound']);
    }

    // Primera activación
    $upd = db()->prepare(
        "UPDATE licenses SET machine_id = ?, activated_at = NOW(), last_check = NOW() WHERE license_key = ?"
    );
    $upd->execute([$machine_id, $key]);
    clear_rate_limit('activate');
    json_out(['status' => 'activated']);

} catch (Exception $e) {
    json_out(['status' => 'error'], 500);
}
