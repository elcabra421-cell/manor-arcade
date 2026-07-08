<?php
require __DIR__ . '/../api/config.php';

define('ADMIN_PASSWORD', 'Torres2025Admin!'); // CAMBIA ESTO

session_start();

// ── CSRF ─────────────────────────────────────────────────────
function csrf_token(): string {
    if (empty($_SESSION['csrf'])) {
        $_SESSION['csrf'] = bin2hex(random_bytes(32));
    }
    return $_SESSION['csrf'];
}
function csrf_check(): void {
    $token = $_POST['csrf'] ?? '';
    if (!hash_equals($_SESSION['csrf'] ?? '', $token)) {
        http_response_code(403); exit('Forbidden');
    }
}

// ── Autenticación ─────────────────────────────────────────────
if (($_POST['action'] ?? '') === 'login') {
    if (hash_equals(ADMIN_PASSWORD, $_POST['password'] ?? '')) {
        session_regenerate_id(true);
        $_SESSION['admin'] = true;
    } else {
        $login_error = 'Contraseña incorrecta';
    }
}
if (($_POST['action'] ?? '') === 'logout') {
    session_destroy();
    header('Location: index.php'); exit;
}
if (!($_SESSION['admin'] ?? false)) { ?>
<!DOCTYPE html>
<html lang="es">
<head><meta charset="UTF-8"><title>Manor Arcade — Admin</title>
<style>
  body{background:#07090C;color:#fff;font-family:Segoe UI,sans-serif;display:flex;align-items:center;justify-content:center;height:100vh;margin:0}
  .box{background:#0E1219;border-radius:16px;padding:40px;width:320px;text-align:center}
  h2{color:#D4AF37;margin:0 0 24px}
  input{width:100%;padding:12px;border-radius:8px;border:1px solid rgba(255,255,255,0.1);background:#1A1F2E;color:#fff;font-size:14px;box-sizing:border-box;margin-bottom:16px}
  button{width:100%;padding:12px;border-radius:8px;border:none;background:#D4AF37;color:#000;font-weight:700;font-size:14px;cursor:pointer}
  .err{color:#FF6B6B;font-size:12px;margin-bottom:12px}
</style></head>
<body><div class="box">
  <h2>MANOR ARCADE</h2>
  <p style="color:rgba(255,255,255,0.5);font-size:13px;margin-bottom:24px">Panel de Licencias</p>
  <?php if (isset($login_error)): ?><p class="err"><?= htmlspecialchars($login_error) ?></p><?php endif ?>
  <form method="post">
    <input type="hidden" name="action" value="login">
    <input type="password" name="password" placeholder="Contraseña" autofocus autocomplete="current-password">
    <button type="submit">Entrar</button>
  </form>
</div></body></html>
<?php exit; }

// ── Acciones (requieren CSRF) — POST→Redirect→GET ─────────────
function redirect_msg(string $msg): void {
    header('Location: index.php?msg=' . urlencode($msg));
    exit;
}

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    csrf_check();
    $action = $_POST['action'] ?? '';

    if ($action === 'generate') {
        $name  = mb_substr(trim($_POST['client_name'] ?? ''), 0, 100);
        $notes = mb_substr(trim($_POST['notes']       ?? ''), 0, 500);
        $key   = generate_key();
        try {
            $stmt = db()->prepare("INSERT INTO licenses (license_key, client_name, notes) VALUES (?,?,?)");
            $stmt->execute([$key, $name ?: null, $notes ?: null]);
            redirect_msg("✅ Clave generada: $key");
        } catch (Exception $e) { redirect_msg("❌ Error al generar clave"); }
    }

    if ($action === 'toggle') {
        $id = (int)$_POST['id'];
        db()->prepare("UPDATE licenses SET is_active = 1 - is_active WHERE id = ?")->execute([$id]);
        redirect_msg("✅ Estado actualizado");
    }

    if ($action === 'reset_machine') {
        $id = (int)$_POST['id'];
        db()->prepare("UPDATE licenses SET machine_id = NULL, activated_at = NULL WHERE id = ?")->execute([$id]);
        redirect_msg("✅ Máquina desvinculada — el cliente puede activar en otra PC");
    }

    if ($action === 'delete') {
        $id = (int)$_POST['id'];
        db()->prepare("DELETE FROM licenses WHERE id = ?")->execute([$id]);
        redirect_msg("✅ Licencia eliminada");
    }
}

$msg = htmlspecialchars($_GET['msg'] ?? '');

$licenses = db()->query("SELECT * FROM licenses ORDER BY created_at DESC")->fetchAll();
$csrf     = csrf_token();

function generate_key(): string {
    $chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    $key = '';
    for ($g = 0; $g < 4; $g++) {
        if ($g) $key .= '-';
        for ($i = 0; $i < 5; $i++) $key .= $chars[random_int(0, strlen($chars)-1)];
    }
    return $key;
}
?>
<!DOCTYPE html>
<html lang="es">
<head><meta charset="UTF-8"><title>Manor Arcade — Licencias</title>
<style>
  *{box-sizing:border-box}
  body{background:#07090C;color:#fff;font-family:Segoe UI,sans-serif;margin:0;padding:0}
  .hdr{background:#0E1219;padding:18px 32px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid rgba(255,255,255,0.06)}
  .hdr h1{margin:0;color:#D4AF37;font-size:18px;letter-spacing:2px}
  .main{padding:32px}
  .msg{background:rgba(212,175,55,0.15);border:1px solid rgba(212,175,55,0.3);border-radius:10px;padding:14px 20px;margin-bottom:24px;font-size:14px}
  .card{background:#0E1219;border-radius:14px;padding:24px;margin-bottom:24px}
  .card h3{margin:0 0 16px;color:#D4AF37;font-size:13px;letter-spacing:2px;text-transform:uppercase}
  input,textarea{padding:10px 14px;border-radius:8px;border:1px solid rgba(255,255,255,0.1);background:#1A1F2E;color:#fff;font-size:13px;width:100%;margin-bottom:12px}
  .row{display:flex;gap:12px}
  .row input{margin-bottom:0}
  button{padding:10px 20px;border-radius:8px;border:none;cursor:pointer;font-size:13px;font-weight:600}
  .btn-gold{background:#D4AF37;color:#000}
  .btn-sm{padding:6px 12px;font-size:12px;border-radius:6px}
  .btn-danger{background:#C0352E;color:#fff}
  .btn-warn{background:#E8A020;color:#000}
  .btn-ok{background:#2E7D32;color:#fff}
  .btn-grey{background:rgba(255,255,255,0.1);color:#fff}
  table{width:100%;border-collapse:collapse;font-size:13px}
  th{text-align:left;padding:10px 12px;color:rgba(255,255,255,0.4);font-weight:600;border-bottom:1px solid rgba(255,255,255,0.06)}
  td{padding:10px 12px;border-bottom:1px solid rgba(255,255,255,0.04);vertical-align:middle}
  .key{font-family:Consolas,monospace;color:#D4AF37;font-size:13px;letter-spacing:1px}
  .badge{display:inline-block;padding:2px 10px;border-radius:20px;font-size:11px;font-weight:700}
  .badge-ok{background:rgba(46,125,50,0.3);color:#6FD99A}
  .badge-off{background:rgba(192,53,46,0.3);color:#FF6B6B}
  .actions{display:flex;gap:6px}
  .inactive td{opacity:0.45}
</style></head>
<body>
<div class="hdr">
  <h1>MANOR ARCADE — LICENCIAS</h1>
  <form method="post">
    <input type="hidden" name="action" value="logout">
    <input type="hidden" name="csrf" value="<?= htmlspecialchars($csrf) ?>">
    <button class="btn-grey btn-sm" type="submit">Cerrar sesión</button>
  </form>
</div>
<div class="main">

<?php if ($msg): ?><div class="msg"><?= htmlspecialchars_decode($msg) ?></div><?php endif ?>

<div class="card">
  <h3>Generar nueva licencia</h3>
  <form method="post">
    <input type="hidden" name="action" value="generate">
    <input type="hidden" name="csrf" value="<?= htmlspecialchars($csrf) ?>">
    <div class="row">
      <input type="text" name="client_name" placeholder="Nombre del cliente (opcional)" maxlength="100">
      <input type="text" name="notes" placeholder="Notas (opcional)" maxlength="500">
      <button type="submit" class="btn-gold">Generar clave</button>
    </div>
  </form>
</div>

<div class="card">
  <h3><?= count($licenses) ?> licencias registradas</h3>
  <table>
    <tr><th>Clave</th><th>Cliente</th><th>Estado</th><th>Máquina vinculada</th><th>Activación</th><th>Último check</th><th>Acciones</th></tr>
    <?php foreach ($licenses as $lic): ?>
    <tr class="<?= $lic['is_active'] ? '' : 'inactive' ?>">
      <td><span class="key"><?= htmlspecialchars($lic['license_key']) ?></span></td>
      <td><?= htmlspecialchars($lic['client_name'] ?? '—') ?></td>
      <td><?= $lic['is_active'] ? '<span class="badge badge-ok">Activa</span>' : '<span class="badge badge-off">Bloqueada</span>' ?></td>
      <td style="font-size:11px;color:rgba(255,255,255,0.4)"><?= $lic['machine_id'] ? htmlspecialchars(substr($lic['machine_id'],0,16)).'…' : '<em>Sin activar</em>' ?></td>
      <td style="font-size:11px;color:rgba(255,255,255,0.4)"><?= htmlspecialchars($lic['activated_at'] ?? '—') ?></td>
      <td style="font-size:11px;color:rgba(255,255,255,0.4)"><?= htmlspecialchars($lic['last_check'] ?? '—') ?></td>
      <td>
        <div class="actions">
          <form method="post">
            <input type="hidden" name="action" value="toggle">
            <input type="hidden" name="id" value="<?= (int)$lic['id'] ?>">
            <input type="hidden" name="csrf" value="<?= htmlspecialchars($csrf) ?>">
            <button type="submit" class="btn-sm <?= $lic['is_active'] ? 'btn-danger' : 'btn-ok' ?>"><?= $lic['is_active'] ? 'Bloquear' : 'Activar' ?></button>
          </form>
          <?php if ($lic['machine_id']): ?>
          <form method="post">
            <input type="hidden" name="action" value="reset_machine">
            <input type="hidden" name="id" value="<?= (int)$lic['id'] ?>">
            <input type="hidden" name="csrf" value="<?= htmlspecialchars($csrf) ?>">
            <button type="submit" class="btn-sm btn-warn">Reset PC</button>
          </form>
          <?php endif ?>
          <form method="post" onsubmit="return confirm('¿Eliminar esta licencia?')">
            <input type="hidden" name="action" value="delete">
            <input type="hidden" name="id" value="<?= (int)$lic['id'] ?>">
            <input type="hidden" name="csrf" value="<?= htmlspecialchars($csrf) ?>">
            <button type="submit" class="btn-sm btn-danger">Eliminar</button>
          </form>
        </div>
      </td>
    </tr>
    <?php endforeach ?>
  </table>
</div>

</div></body></html>
