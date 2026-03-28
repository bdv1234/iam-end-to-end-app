-- ===========================================
-- Initialize databases and users for the stack
-- This script runs ONCE when MySQL starts for the first time
-- ===========================================

-- Keycloak database and user
CREATE DATABASE IF NOT EXISTS keycloak CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'keycloak'@'%' IDENTIFIED BY 'keycloakpassword123';
GRANT ALL PRIVILEGES ON keycloak.* TO 'keycloak'@'%';

-- Application database (tasks) and user
CREATE DATABASE IF NOT EXISTS taskdb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'taskuser'@'%' IDENTIFIED BY 'taskpassword123';
GRANT ALL PRIVILEGES ON taskdb.* TO 'taskuser'@'%';

FLUSH PRIVILEGES;
