alter table public.users
  add column if not exists email text,
  add column if not exists display_name text,
  add column if not exists updated_at timestamptz not null default now();

revoke update on public.users from authenticated;
grant update (preferred_language, accessibility_preferences, display_name)
  on public.users to authenticated;

create or replace function public.handle_new_auth_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.users (id, email, display_name)
  values (
    new.id,
    new.email,
    nullif(btrim(new.raw_user_meta_data ->> 'full_name'), '')
  )
  on conflict (id) do update
  set email = excluded.email,
      display_name = coalesce(public.users.display_name, excluded.display_name),
      updated_at = now();
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert or update of email, raw_user_meta_data on auth.users
  for each row execute procedure public.handle_new_auth_user();

update public.users as profile
set email = auth_user.email,
    updated_at = now()
from auth.users as auth_user
where profile.id = auth_user.id
  and profile.email is distinct from auth_user.email;
