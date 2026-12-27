-- Run once in an empty installation. No phone numbers are stored.
set search_path = dispatch, public;
insert into customers(id,name,area) values
 (1,'Aanya Mehta','Bandra West'),(2,'Kabir Rao','Juhu'),(3,'Diya Shah','Andheri'),
 (4,'Arjun Das','Powai'),(5,'Nisha Jain','Khar'),(6,'Zoya Ali','Worli'),
 (7,'Ishaan Verma','Kurla'),(8,'Kavya Roy','Dadar'),(9,'Veer Patil','Malad'),
 (10,'Anika Bose','Chembur'),(11,'Rohan Sen','Borivali'),(12,'Mira Sood','Bandra East'),
 (13,'Raj Sethi','Goregaon'),(14,'Pari Shah','Parel');
insert into preferences(customer_id) select id from customers;
insert into technicians values (1,'Neel Kapoor'),(2,'Tara Singh'),(3,'Dev Iyer');
insert into availability(tech_id,day,slot)
select id, (now() at time zone 'Asia/Kolkata')::date + d, h
from technicians cross join generate_series(1,7) d cross join unnest(array[9,11,14,16]) h;
insert into visits(id,customer_id) select id,id from customers where id <= 10;
insert into schedule(visit_id,tech_id,day,slot)
select row_number() over(order by slot,tech_id), tech_id,day,slot
from availability where day=(select min(day) from availability)
order by slot,tech_id limit 10;
insert into waitlist(customer_id,day,slot)
select id, (select min(day) from availability),case id when 12 then 11 when 14 then 16 end
from customers where id>10 order by id;
reset search_path;
