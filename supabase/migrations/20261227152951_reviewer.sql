-- Public simulation reads synthetic records only. The server replays edits in memory.
do $$
declare t text;
begin
 if not exists(select from pg_roles where rolname='dispatch_reader') then
   create role dispatch_reader nologin;
 end if;
 grant usage on schema dispatch to dispatch_reader;
 foreach t in array array['customers','technicians','visits','availability','schedule','waitlist','preferences'] loop
   execute format('grant select on dispatch.%I to dispatch_reader',t);
   execute format('create policy reviewer on dispatch.%I for select to dispatch_reader using (true)',t);
 end loop;
 revoke all on dispatch.responses from dispatch_reader;
end $$;
