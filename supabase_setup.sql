-- BiasharaDesk KE: run once in Supabase SQL Editor
create extension if not exists pgcrypto;
create sequence if not exists order_seq;

create table businesses(
  id uuid primary key default gen_random_uuid(),
  name text not null, phone text, payment_instructions text default '',
  plan text not null default 'trial' check (plan in ('trial','starter','business','premium')),
  trial_ends date default (current_date + 14), created_at timestamptz default now());
create table profiles(
  id uuid primary key references auth.users on delete cascade,
  business_id uuid not null references businesses on delete cascade,
  role text not null default 'owner' check (role in ('owner','staff','admin')));

create function my_business() returns uuid language sql stable security definer set search_path=public
as $$ select business_id from profiles where id = auth.uid() $$;

create function register_business(p_name text) returns uuid language plpgsql security definer set search_path=public as $$
declare b uuid; begin
  if auth.uid() is null then raise exception 'not authenticated'; end if;
  if exists(select 1 from profiles where id=auth.uid()) then raise exception 'already registered'; end if;
  insert into businesses(name) values (left(trim(p_name),100)) returning id into b;
  insert into profiles(id,business_id,role) values (auth.uid(),b,'owner');
  return b; end $$;

create table customers(id uuid primary key default gen_random_uuid(), business_id uuid not null default my_business() references businesses on delete cascade,
  name text not null, phone text, created_at timestamptz default now());
create table products(id uuid primary key default gen_random_uuid(), business_id uuid not null default my_business() references businesses on delete cascade,
  name text not null, category text, description text, buy_price numeric not null default 0 check (buy_price>=0),
  sell_price numeric not null default 0 check (sell_price>=0), stock int not null default 0, low_stock int not null default 5, created_at timestamptz default now());
create table orders(id uuid primary key default gen_random_uuid(), business_id uuid not null default my_business() references businesses on delete cascade,
  customer_id uuid not null references customers, order_no text, status text not null default 'pending'
  check (status in ('pending','processing','completed','cancelled')), delivery_info text, created_at timestamptz default now(), unique(business_id,order_no));
create table order_items(id uuid primary key default gen_random_uuid(), business_id uuid not null default my_business() references businesses on delete cascade,
  order_id uuid not null references orders on delete cascade, product_id uuid references products on delete set null,
  name text not null, qty int not null check (qty>0), price numeric not null check (price>=0));
create table payments(id uuid primary key default gen_random_uuid(), business_id uuid not null default my_business() references businesses on delete cascade,
  order_id uuid not null references orders on delete cascade, method text not null check (method in ('M-PESA','Cash','Bank transfer','Other')),
  mpesa_code text, amount numeric not null check (amount>0), paid_on date not null default current_date, note text, created_at timestamptz default now());
create unique index payments_code_uq on payments(business_id, mpesa_code) where mpesa_code is not null;
create index on orders(business_id, created_at desc);

create function set_order_no() returns trigger language plpgsql as $$ begin
  new.order_no := 'ORD-' || lpad(nextval('order_seq')::text, 6, '0'); return new; end $$;
create trigger t_order_no before insert on orders for each row execute function set_order_no();
create function items_stock() returns trigger language plpgsql as $$ begin
  update products set stock = stock - new.qty where id = new.product_id; return new; end $$;
create trigger t_items_stock after insert on order_items for each row execute function items_stock();
create function order_restock() returns trigger language plpgsql as $$ begin
  update products p set stock = p.stock + i.qty from order_items i where i.order_id = new.id and p.id = i.product_id; return new; end $$;
create trigger t_order_restock after update of status on orders for each row
  when (new.status='cancelled' and old.status<>'cancelled') execute function order_restock();

create view order_summary with (security_invoker=true) as
select o.*, c.name as customer, c.phone,
  coalesce((select sum(qty*price) from order_items i where i.order_id=o.id),0) as total,
  coalesce((select sum(amount) from payments p where p.order_id=o.id),0) as paid
from orders o join customers c on c.id=o.customer_id;

-- Row Level Security: every row belongs to exactly one business
alter table businesses enable row level security;
alter table profiles enable row level security;
create policy own_business_read on businesses for select to authenticated using (id = my_business());
create policy own_business_update on businesses for update to authenticated using (id = my_business()) with check (id = my_business());
create policy own_profile_read on profiles for select to authenticated using (id = auth.uid());
do $$ declare t text; begin
  foreach t in array array['customers','products','orders','order_items','payments'] loop
    execute format('alter table %I enable row level security', t);
    execute format('create policy tenant_all on %I for all to authenticated using (business_id = my_business()) with check (business_id = my_business())', t);
  end loop; end $$;

grant usage on schema public to authenticated;
grant select, insert, update, delete on all tables in schema public to authenticated;
grant usage on sequence order_seq to authenticated;
revoke insert, update, delete on businesses, profiles from authenticated;
grant update (name, phone, payment_instructions) on businesses to authenticated;  -- plan cannot be self-edited
revoke execute on function register_business(text) from public, anon;
grant execute on function register_business(text), my_business() to authenticated;
