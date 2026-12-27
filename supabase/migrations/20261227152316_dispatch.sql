create schema dispatch;
revoke all on schema dispatch from public;
do $$ begin if not exists(select from pg_roles where rolname='dispatch_app') then create role dispatch_app nologin; end if; end $$;
grant usage on schema dispatch to dispatch_app;
set search_path = dispatch, public;
create table customers(id int primary key, name text not null, area text not null);
create table preferences(customer_id int primary key references customers, do_not_call boolean not null default false);
create table technicians(id int primary key, name text not null);
-- All appointments are two hours. Restricting starts makes overlap impossible.
create table availability(
 tech_id int references technicians, day date, slot int check(slot in (9,11,14,16)),
 primary key(tech_id,day,slot)
);
create table visits(
 id int primary key, customer_id int not null references customers,
 status text not null default 'pending' check(status in ('pending','confirmed','cancelled','rescheduled','review')),
 details jsonb not null default '{}', attempts int not null default 0 check(attempts between 0 and 3),
 invalid_keys int not null default 0 check(invalid_keys between 0 and 3),
 pending_intent text check(pending_intent in ('confirm','reschedule'))
);
create unique index one_active_visit on visits(customer_id) where status <> 'cancelled';
create table schedule(
 visit_id int primary key references visits, tech_id int not null, day date not null, slot int not null,
 foreign key(tech_id,day,slot) references availability,
 unique(tech_id,day,slot)
);
create index daily_schedule on schedule(day,slot);
create table waitlist(
 customer_id int primary key references customers, day date not null,slot int check(slot in (9,11,14,16)),
 position bigint generated always as identity unique, allocated_visit int unique references visits
);
create table responses(
 event_id uuid primary key, visit_id int not null references visits, kind text not null check(kind in ('key','text','start','no_answer')),
 reply text not null, result jsonb not null, exported boolean not null default false
);
create table escalations(
 event_id uuid primary key references responses, visit_id int not null references visits, reason text not null,
 urgent boolean not null, resolution text check(length(trim(resolution))>0), resolved_at timestamptz,
 check ((resolution is null)=(resolved_at is null))
);
create function touch() returns trigger language plpgsql set search_path='' as $$
begin new.updated_at=clock_timestamp(); return new; end $$;
revoke all on function touch() from public;
do $migration$
declare t text;
begin
 foreach t in array array['customers','technicians','preferences','availability','visits','schedule','waitlist','responses','escalations'] loop
 execute format('alter table dispatch.%I add created_at timestamptz not null default clock_timestamp(), add updated_at timestamptz not null default clock_timestamp()',t);
 execute format('create trigger stamp before update on dispatch.%I for each row execute function dispatch.touch()',t);
 execute format('alter table dispatch.%I enable row level security',t);
 execute format('create policy backend on dispatch.%I to dispatch_app using (true) with check (true)',t);
 end loop;
end $migration$;
create index visit_history on responses(visit_id,created_at);
create index outbox on responses(created_at) where not exported;
create index review_visit on escalations(visit_id,resolved_at);
create index requested_day on waitlist(day,position) where allocated_visit is null;
grant select on all tables in schema dispatch to dispatch_app;
grant insert,update on visits,schedule,escalations to dispatch_app;
grant delete on schedule to dispatch_app;
grant insert,update(exported) on responses to dispatch_app;
grant update(do_not_call) on preferences to dispatch_app;
grant update(allocated_visit) on waitlist to dispatch_app;
reset search_path;

