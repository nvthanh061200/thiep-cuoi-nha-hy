-- Run in Supabase SQL Editor, once. Safe to run again; does not overwrite data.
create table if not exists public.hy_state (
  id integer primary key check (id = 1),
  revision bigint not null default 0,
  payload jsonb,
  updated_at timestamptz not null default now()
);
alter table public.hy_state enable row level security;
revoke all on public.hy_state from anon, authenticated;
grant select, insert, update on public.hy_state to service_role;
insert into public.hy_state(id) values (1) on conflict (id) do nothing;
-- Public READ of images only; no anonymous upload/delete policies.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('hy-images','hy-images',true, 2500000, array['image/webp'])
on conflict (id) do nothing;
