\set ON_ERROR_STOP on
\getenv app_user DB_USER
\getenv app_password DB_PASSWORD
\getenv app_database POSTGRES_DB
BEGIN;
CREATE ROLE :"app_user" LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS
    PASSWORD :'app_password';
GRANT CONNECT ON DATABASE :"app_database" TO :"app_user";
COMMIT;
