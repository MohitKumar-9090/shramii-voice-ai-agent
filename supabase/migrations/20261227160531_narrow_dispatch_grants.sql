-- Runtime may create bookings and log calls, but cannot rewrite ownership or audit fields.
revoke insert, update on dispatch.visits, dispatch.schedule, dispatch.escalations from dispatch_app;
revoke insert on dispatch.responses from dispatch_app;

grant insert (id, customer_id),
      update (status, details, attempts, invalid_keys, pending_intent)
  on dispatch.visits to dispatch_app;
grant insert (visit_id, tech_id, day, slot), update (tech_id, day, slot)
  on dispatch.schedule to dispatch_app;
grant insert (event_id, visit_id, reason, urgent), update (resolution, resolved_at)
  on dispatch.escalations to dispatch_app;
grant insert (event_id, visit_id, kind, reply, result)
  on dispatch.responses to dispatch_app;
