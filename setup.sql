-- Crear base de datos
CREATE DATABASE IF NOT EXISTS mastercode CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE mastercode;

-- Tabla usuarios
CREATE TABLE IF NOT EXISTS usuarios (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    nombre   VARCHAR(100) NOT NULL,
    correo   VARCHAR(150) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    rol      ENUM('estudiante','docente') DEFAULT 'estudiante',
    creado   DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Tabla ranking
CREATE TABLE IF NOT EXISTS ranking (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL,
    puntos     INT DEFAULT 0,
    nivel_max  INT DEFAULT 0,
    fecha      DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
);

-- Usuario docente de prueba (password: admin123)
INSERT IGNORE INTO usuarios(nombre, correo, password, rol)
VALUES ('Docente Admin', 'docente@codemaster.com', 'admin123', 'docente');
