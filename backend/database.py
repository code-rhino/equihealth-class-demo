import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

logger = logging.getLogger("equihealth.database")

DATABASE_URL = "postgresql://monitor:monitor123@localhost:5432/equipment_health"

# echo=False — we replaced SQLAlchemy's raw SQL dumps with our own instructional logs
engine = create_engine(DATABASE_URL, echo=False)

SessionLocal = sessionmaker(bind=engine)


def get_db():
    """
    FastAPI "dependency injection" — this function is called automatically
    before each request. It opens a database session, hands it to your
    endpoint function, and closes it when the request is done.
    """
    logger.info("[DATABASE] Opening a new database session for this request")
    db = SessionLocal()
    try:
        yield db
    finally:
        logger.info("[DATABASE] Closing database session — request is done")
        db.close()
