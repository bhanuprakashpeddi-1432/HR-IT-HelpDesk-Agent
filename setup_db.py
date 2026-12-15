from pathlib import Path
import os
from psycopg import sql
from policy import HINTS, chunks, connect, vector

with connect("postgres") as db:
    db.autocommit = True
    db.execute(Path("db/001_demo_seed.sql").read_text())
    with db.transaction():
        db.execute("""
            CREATE EXTENSION IF NOT EXISTS vector;
            CREATE TABLE IF NOT EXISTS chunks(source text PRIMARY KEY, body text, embedding vector(384));
            TRUNCATE chunks;
            ALTER TABLE chunks DROP CONSTRAINT IF EXISTS chunks_pkey;
            ALTER TABLE chunks ADD COLUMN IF NOT EXISTS variant int;
            ALTER TABLE chunks ADD PRIMARY KEY (source, variant);
            ALTER TABLE chunks ALTER COLUMN embedding TYPE vector(384);
            CREATE OR REPLACE VIEW my_leave AS
              SELECT annual_entitlement - days_used AS remaining
              FROM employee_leave WHERE employee_id = 'E102';
            REVOKE CREATE ON SCHEMA public FROM PUBLIC;
        """)
        for role in ("policy", "leave"):
            name = sql.Identifier(role)
            if not db.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)).fetchone():
                db.execute(sql.SQL("CREATE ROLE {} LOGIN").format(name))
            db.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                name, sql.Literal(os.environ[role.upper() + "_PASSWORD"])))
            db.execute(sql.SQL("ALTER ROLE {} SET default_transaction_read_only = on").format(name))
        db.execute('GRANT SELECT ON chunks TO policy; GRANT SELECT ON my_leave TO "leave"')
        for source, body in chunks():
            hints = HINTS[source.split(" / ")[1]]
            for index, text in enumerate([hints + " " + body, body, *hints.replace("? ", ". ").split(". ")]):
                db.execute("INSERT INTO chunks(source,body,embedding,variant) VALUES (%s,%s,%s::vector,%s)",
                           (source, body, vector(text), index))
