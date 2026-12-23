-- Safety layer 2 (D6): a database user that can only READ the olist tables.
-- Run as the admin user, passing the new password as a psql variable:
--   psql -U postgres -h localhost -d olist -v ro_password=... -f sql/create_readonly_user.sql
-- Safe to run again: it resets the password and re-applies the grants.

SELECT 'CREATE ROLE olist_readonly LOGIN'
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'olist_readonly')
\gexec

-- No superuser, no creating databases or roles.
ALTER ROLE olist_readonly WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'ro_password';

-- Every session of this role is read-only and limited to 10 seconds per statement,
-- enforced by PostgreSQL itself, whatever the application code does.
ALTER ROLE olist_readonly SET default_transaction_read_only = on;
ALTER ROLE olist_readonly SET statement_timeout = '10s';
ALTER ROLE olist_readonly SET search_path = olist;

GRANT CONNECT ON DATABASE olist TO olist_readonly;
GRANT USAGE ON SCHEMA olist TO olist_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA olist TO olist_readonly;           -- SELECT only
ALTER DEFAULT PRIVILEGES IN SCHEMA olist GRANT SELECT ON TABLES TO olist_readonly;
