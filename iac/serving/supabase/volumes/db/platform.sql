-- Platform catalog mirror exposed through PostgREST (REL-SUPABASE-REST-01).
-- The catalog sync job populates this table with Unity Catalog metadata using
-- the service_role key; anon/authenticated clients get read-only access.
CREATE TABLE IF NOT EXISTS public.platform_tables (
  full_name text PRIMARY KEY,
  catalog text NOT NULL,
  schema_name text NOT NULL,
  table_name text NOT NULL,
  table_type text,
  data_source_format text,
  storage_location text,
  synced_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.platform_tables OWNER TO postgres;
GRANT SELECT ON public.platform_tables TO anon, authenticated;
GRANT ALL ON public.platform_tables TO service_role;
