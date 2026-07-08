-- Ejecutar en phpMyAdmin → tu BD → pestaña SQL
-- Solo necesitas correrlo una vez

CREATE TABLE IF NOT EXISTS rate_limits (
    ip            VARCHAR(45)  NOT NULL,
    endpoint      VARCHAR(20)  NOT NULL,
    attempts      INT          NOT NULL DEFAULT 1,
    blocked_until DATETIME     DEFAULT NULL,
    last_attempt  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (ip, endpoint)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
