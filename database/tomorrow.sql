select t.name as technician, s.day, s.slot as hour_ist, c.name as customer, v.status, v.id as visit
from dispatch.schedule s
join dispatch.technicians t on t.id=s.tech_id
join dispatch.visits v on v.id=s.visit_id
join dispatch.customers c on c.id=v.customer_id
where s.day = (now() at time zone 'Asia/Kolkata')::date + 1
order by t.name, s.slot;
