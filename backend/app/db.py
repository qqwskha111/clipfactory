from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    Base.metadata.create_all(bind=engine)
    with engine.begin() as c:
        c.execute(text("ALTER TABLE jobs ADD COLUMN IF NOT EXISTS project_id VARCHAR(36) REFERENCES cartoon_projects(id) ON DELETE CASCADE"))
        c.execute(text("ALTER TABLE jobs ADD COLUMN IF NOT EXISTS episode_index INTEGER"))