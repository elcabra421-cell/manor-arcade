-- ============================================================
-- Manor Arcade — Sistema de Licencias
-- Ejecutar en cPanel → phpMyAdmin → tu base de datos
-- ============================================================

CREATE TABLE IF NOT EXISTS licenses (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    license_key     VARCHAR(29)  NOT NULL UNIQUE,
    client_name     VARCHAR(100) DEFAULT NULL,
    machine_id      VARCHAR(64)  DEFAULT NULL,
    activated_at    DATETIME     DEFAULT NULL,
    last_check      DATETIME     DEFAULT NULL,
    is_active       TINYINT(1)   NOT NULL DEFAULT 1,
    notes           TEXT         DEFAULT NULL,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Índices para búsquedas rápidas
CREATE INDEX idx_key       ON licenses (license_key);
CREATE INDEX idx_machine   ON licenses (machine_id);
CREATE INDEX idx_active    ON licenses (is_active);
