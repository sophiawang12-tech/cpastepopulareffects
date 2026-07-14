from sqlmodel import SQLModel, Session, create_engine

_engine = None


def init_engine(database_url: str):
    global _engine
    _engine = create_engine(database_url, connect_args={"check_same_thread": False})
    return _engine


def get_engine():
    if _engine is None:
        raise RuntimeError("engine not initialized — call init_engine()")
    return _engine


def create_db_and_tables():
    SQLModel.metadata.create_all(get_engine())


def get_session():
    with Session(get_engine()) as session:
        yield session
