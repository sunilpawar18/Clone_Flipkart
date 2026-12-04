use flip_clone

create table user(
usid int auto_increment primary key,
mobile varchar(10),
created timestamp,
updated timestamp,
status boolean
)

create table Address(
adsid int auto_increment primary key,
usid int not null,
pincode varchar(10),
landmark varchar(10),
state varchar(20),
latitude decimal(10,8),
longtitude decimal(11,8),
location_name varchar(255)
)