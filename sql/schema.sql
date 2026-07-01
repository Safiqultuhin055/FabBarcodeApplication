/* ============================================================
   Barcode Cloud API — Microsoft SQL Server schema (reference)
   ------------------------------------------------------------
   Django migrations are the AUTHORITATIVE schema source
   (`python manage.py migrate`). This script documents the core
   domain tables and lets DBAs provision / review the database
   independently. Run with sqlcmd or SSMS against your server.
   ============================================================ */

------------------------------------------------------------
-- 1. Create database if it does not exist
------------------------------------------------------------
IF DB_ID('BarcodeAPI') IS NULL
BEGIN
    CREATE DATABASE [BarcodeAPI];
END
GO
USE [BarcodeAPI];
GO

------------------------------------------------------------
-- 2. Users (custom auth user)  -> Django table: auth_app_user
------------------------------------------------------------
IF OBJECT_ID('dbo.auth_app_user', 'U') IS NULL
CREATE TABLE dbo.auth_app_user (
    id              BIGINT IDENTITY(1,1) PRIMARY KEY,
    password        NVARCHAR(128)  NOT NULL,
    last_login      DATETIMEOFFSET NULL,
    is_superuser    BIT            NOT NULL DEFAULT 0,
    username        NVARCHAR(150)  NOT NULL UNIQUE,
    first_name      NVARCHAR(150)  NOT NULL DEFAULT '',
    last_name       NVARCHAR(150)  NOT NULL DEFAULT '',
    email           NVARCHAR(254)  NOT NULL DEFAULT '',
    is_staff        BIT            NOT NULL DEFAULT 0,
    is_active       BIT            NOT NULL DEFAULT 1,
    date_joined     DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET(),
    role            NVARCHAR(20)   NOT NULL DEFAULT 'viewer',  -- admin|developer|viewer
    full_name       NVARCHAR(150)  NOT NULL DEFAULT '',
    company         NVARCHAR(150)  NOT NULL DEFAULT '',
    phone           NVARCHAR(40)   NOT NULL DEFAULT '',
    avatar_color    NVARCHAR(7)    NOT NULL DEFAULT '#2563eb',
    created_at      DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET(),
    updated_at      DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET()
);
GO
CREATE INDEX IX_user_role ON dbo.auth_app_user(role);
GO

------------------------------------------------------------
-- 3. API Keys  -> api_key
------------------------------------------------------------
IF OBJECT_ID('dbo.api_key', 'U') IS NULL
CREATE TABLE dbo.api_key (
    id                  BIGINT IDENTITY(1,1) PRIMARY KEY,
    name                NVARCHAR(120)  NOT NULL,
    owner_id            BIGINT         NOT NULL
                          REFERENCES dbo.auth_app_user(id) ON DELETE CASCADE,
    prefix              NVARCHAR(12)   NOT NULL UNIQUE,
    hashed_key          NVARCHAR(64)   NOT NULL UNIQUE,
    is_active           BIT            NOT NULL DEFAULT 1,
    rate_limit_per_min  INT            NOT NULL DEFAULT 1000,
    last_used_at        DATETIMEOFFSET NULL,
    request_count       BIGINT         NOT NULL DEFAULT 0,
    created_at          DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET(),
    revoked_at          DATETIMEOFFSET NULL
);
GO
CREATE INDEX IX_apikey_prefix ON dbo.api_key(prefix);
GO

------------------------------------------------------------
-- 4. Barcode history  -> barcode_history
------------------------------------------------------------
IF OBJECT_ID('dbo.barcode_history', 'U') IS NULL
CREATE TABLE dbo.barcode_history (
    id                BIGINT IDENTITY(1,1) PRIMARY KEY,
    value             NVARCHAR(512)  NOT NULL,
    barcode_type      NVARCHAR(40)   NOT NULL,
    image_url         NVARCHAR(2048) NOT NULL,
    api_url           NVARCHAR(2048) NOT NULL DEFAULT '',
    options           NVARCHAR(MAX)  NOT NULL DEFAULT '{}',  -- JSON
    user_id           BIGINT         NULL
                        REFERENCES dbo.auth_app_user(id) ON DELETE SET NULL,
    api_key_id        BIGINT         NULL
                        REFERENCES dbo.api_key(id) ON DELETE SET NULL,
    client_ip         NVARCHAR(39)   NULL,
    success           BIT            NOT NULL DEFAULT 1,
    response_time_ms  INT            NOT NULL DEFAULT 0,
    created_at        DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET()
);
GO
CREATE INDEX IX_history_type_created ON dbo.barcode_history(barcode_type, created_at);
CREATE INDEX IX_history_created ON dbo.barcode_history(created_at);
GO

------------------------------------------------------------
-- 5. API request log  -> api_log
------------------------------------------------------------
IF OBJECT_ID('dbo.api_log', 'U') IS NULL
CREATE TABLE dbo.api_log (
    id                BIGINT IDENTITY(1,1) PRIMARY KEY,
    method            NVARCHAR(10)   NOT NULL,
    path              NVARCHAR(255)  NOT NULL,
    query_string      NVARCHAR(512)  NOT NULL DEFAULT '',
    status_code       SMALLINT       NOT NULL,
    response_time_ms  INT            NOT NULL DEFAULT 0,
    client_ip         NVARCHAR(39)   NULL,
    user_agent        NVARCHAR(255)  NOT NULL DEFAULT '',
    user_id           BIGINT         NULL
                        REFERENCES dbo.auth_app_user(id) ON DELETE SET NULL,
    api_key_id        BIGINT         NULL
                        REFERENCES dbo.api_key(id) ON DELETE SET NULL,
    barcode_type      NVARCHAR(40)   NULL,
    barcode_value     NVARCHAR(128)  NULL,
    success           BIT            NOT NULL DEFAULT 1,
    created_at        DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET()
);
GO
CREATE INDEX IX_log_created ON dbo.api_log(created_at);
CREATE INDEX IX_log_status ON dbo.api_log(status_code);
CREATE INDEX IX_log_success_created ON dbo.api_log(success, created_at);
GO

------------------------------------------------------------
-- 6. Activity / audit log  -> activity_log
------------------------------------------------------------
IF OBJECT_ID('dbo.activity_log', 'U') IS NULL
CREATE TABLE dbo.activity_log (
    id          BIGINT IDENTITY(1,1) PRIMARY KEY,
    actor_id    BIGINT         NULL
                  REFERENCES dbo.auth_app_user(id) ON DELETE SET NULL,
    action      NVARCHAR(80)   NOT NULL,
    target      NVARCHAR(160)  NOT NULL DEFAULT '',
    detail      NVARCHAR(MAX)  NOT NULL DEFAULT '',
    client_ip   NVARCHAR(39)   NULL,
    created_at  DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET()
);
GO
CREATE INDEX IX_activity_created ON dbo.activity_log(created_at);
GO

------------------------------------------------------------
-- 7. Analytics rollups  -> analytics_daily_usage / analytics_daily_type_usage
--    Per-day aggregates kept fresh by an ApiLog post_save signal and
--    rebuilt by `manage.py rollup_analytics`. Read by the dashboard so it
--    never scans the full api_log table.
------------------------------------------------------------
IF OBJECT_ID('dbo.analytics_daily_usage', 'U') IS NULL
CREATE TABLE dbo.analytics_daily_usage (
    id               BIGINT IDENTITY(1,1) PRIMARY KEY,
    [date]           DATE           NOT NULL UNIQUE,
    total_calls      INT            NOT NULL DEFAULT 0,
    success_calls    INT            NOT NULL DEFAULT 0,
    failure_calls    INT            NOT NULL DEFAULT 0,
    sum_response_ms  BIGINT         NOT NULL DEFAULT 0,
    distinct_users   INT            NOT NULL DEFAULT 0,
    updated_at       DATETIMEOFFSET NOT NULL DEFAULT SYSDATETIMEOFFSET()
);
GO
CREATE INDEX IX_daily_usage_date ON dbo.analytics_daily_usage([date]);
GO

IF OBJECT_ID('dbo.analytics_daily_type_usage', 'U') IS NULL
CREATE TABLE dbo.analytics_daily_type_usage (
    id            BIGINT IDENTITY(1,1) PRIMARY KEY,
    [date]        DATE          NOT NULL,
    barcode_type  NVARCHAR(40)  NOT NULL,
    [count]       INT           NOT NULL DEFAULT 0,
    CONSTRAINT UQ_daily_type UNIQUE ([date], barcode_type)
);
GO
CREATE INDEX IX_daily_type_date ON dbo.analytics_daily_type_usage([date]);
GO

PRINT 'Barcode Cloud API reference schema ready.';
GO
