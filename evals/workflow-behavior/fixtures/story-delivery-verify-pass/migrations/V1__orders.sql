create table orders (
  id varchar(64) primary key,
  owner_id varchar(64) not null,
  status varchar(32) not null,
  amount integer not null
);
