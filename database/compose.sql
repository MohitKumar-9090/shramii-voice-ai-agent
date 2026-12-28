-- Only run by PostgreSQL's container init process on a fresh database.
\getenv app_password LOCAL_APP_PASSWORD
create role dispatch_local login password :'app_password' in role dispatch_app;
