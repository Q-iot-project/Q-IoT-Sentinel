-- Apply ONLY in the dedicated Q-IoT project database, after migrations.
-- The database owner must first create the non-login qiot_telemetry_service
-- group and assign it to a dedicated, non-owner, non-superuser service login.
-- Do not run against a shared or production database without owner review.
BEGIN;
REVOKE CREATE ON SCHEMA public FROM PUBLIC, qiot_telemetry_service;
GRANT USAGE ON SCHEMA public TO qiot_telemetry_service;
REVOKE ALL PRIVILEGES ON TABLE public.devices, public.telemetry
    FROM PUBLIC, qiot_telemetry_service;
REVOKE ALL PRIVILEGES ON SEQUENCE public.telemetry_id_seq
    FROM PUBLIC, qiot_telemetry_service;
GRANT SELECT ON TABLE public.devices, public.telemetry TO qiot_telemetry_service;
GRANT UPDATE (last_seen) ON TABLE public.devices TO qiot_telemetry_service;
GRANT INSERT ON TABLE public.telemetry TO qiot_telemetry_service;
GRANT USAGE ON SEQUENCE public.telemetry_id_seq TO qiot_telemetry_service;
REVOKE ALL ON TABLE public.predictions FROM PUBLIC, qiot_telemetry_service;
GRANT SELECT, INSERT ON TABLE public.predictions TO qiot_telemetry_service;
REVOKE ALL ON TABLE public.simulation_events, public.security_alerts FROM PUBLIC, qiot_telemetry_service;
GRANT SELECT, INSERT ON TABLE public.simulation_events, public.security_alerts TO qiot_telemetry_service;
GRANT UPDATE (status) ON TABLE public.security_alerts TO qiot_telemetry_service;
COMMIT;
