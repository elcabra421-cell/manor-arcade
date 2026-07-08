<?php
// ============================================================
// CONFIGURACIÓN
// ============================================================

define('DB_HOST', 'localhost');
define('DB_NAME', 'alexist3_manor');
define('DB_USER', 'alexist3_torres');
define('DB_PASS', 'Midas-k12');

define('API_SECRET', 'TCM_MANOR_2025_SECRET_XK9');

// Intentos máximos antes de bloquear la IP (por endpoint)
define('RATE_MAX',    10);   // intentos fallidos
define('RATE_WINDOW', 900);  // ventana en segundos (15 min)
define('RATE_BLOCK',  3600); // bloqueo en segundos (1 hora)

// ============================================================
// No tocar abajo de aquí
// ============================================================

function db(): PDO {
    static $pdo = null;
    if ($pdo === null) {
        $pdo = new PDO(
            'mysql:host=' . DB_HOST . ';dbname=' . DB_NAME . ';charset=utf8mb4',
            DB_USER, DB_PASS,
            [PDO::ATTR_ERRMODE       => PDO::ERRMODE_EXCEPTION,
             PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
             PDO::ATTR_EMULATE_PREPARES   => false]
        );
    }
    return $pdo;
}

function json_out(array $data, int $code = 200): void {
    http_response_code($code);
    header('Content-Type: application/json');
    echo json_encode($data);
    exit;
}

function check_secret(array $data): void {
    $secret = $data['secret'] ?? '';
    if (!hash_equals(API_SECRET, $secret)) {
        json_out(['status' => 'forbidden'], 403);
    }
}

function get_client_ip(): string {
    return $_SERVER['REMOTE_ADDR'] ?? '0.0.0.0';
}

function check_rate_limit(string $endpoint): void {
    $ip = get_client_ip();
    try {
        $db = db();
        $stmt = $db->prepare("SELECT attempts, blocked_until FROM rate_limits WHERE ip = ? AND endpoint = ?");
        $stmt->execute([$ip, $endpoint]);
        $row = $stmt->fetch();

        if ($row) {
            // Actualmente bloqueado
            if ($row['blocked_until'] && new DateTime() < new DateTime($row['blocked_until'])) {
                json_out(['status' => 'rate_limited'], 429);
            }
            // Demasiados intentos en la ventana
            if ($row['attempts'] >= RATE_MAX && !$row['blocked_until']) {
                $stmt2 = $db->prepare(
                    "UPDATE rate_limits SET blocked_until = DATE_ADD(NOW(), INTERVAL " . RATE_BLOCK . " SECOND), attempts = 0 WHERE ip = ? AND endpoint = ?"
                );
                $stmt2->execute([$ip, $endpoint]);
                json_out(['status' => 'rate_limited'], 429);
            }
        }
    } catch (Exception $e) {
        // Si falla la tabla de rate limiting, seguimos (no bloqueamos usuarios legítimos)
    }
}

function record_failed_attempt(string $endpoint): void {
    $ip = get_client_ip();
    try {
        $db = db();
        $stmt = $db->prepare(
            "INSERT INTO rate_limits (ip, endpoint, attempts, last_attempt)
             VALUES (?, ?, 1, NOW())
             ON DUPLICATE KEY UPDATE
               attempts = IF(blocked_until IS NULL OR blocked_until < NOW(), attempts + 1, attempts),
               blocked_until = IF(blocked_until IS NOT NULL AND blocked_until > NOW(), blocked_until, NULL)"
        );
        $stmt->execute([$ip, $endpoint]);
    } catch (Exception $e) {}
}

function clear_rate_limit(string $endpoint): void {
    $ip = get_client_ip();
    try {
        $stmt = db()->prepare("DELETE FROM rate_limits WHERE ip = ? AND endpoint = ?");
        $stmt->execute([$ip, $endpoint]);
    } catch (Exception $e) {}
}

function validate_key(string $key): bool {
    return (bool) preg_match('/^[A-Z0-9]{5}-[A-Z0-9]{5}-[A-Z0-9]{5}-[A-Z0-9]{5}$/', $key);
}

function validate_machine_id(string $id): bool {
    return (bool) preg_match('/^[0-9a-f]{8,64}$/i', $id);
}
