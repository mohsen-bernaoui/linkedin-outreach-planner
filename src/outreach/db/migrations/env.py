from alembic import context

from outreach.db.models import Base
from outreach.db.session import engine

with engine().connect() as connection:
    connection.exec_driver_sql('SELECT pg_advisory_xact_lock(4710)')    # app and watch start together
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
    connection.commit()
