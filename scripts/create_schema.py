from app.db import Base, engine
from app.models import History, Layout


if __name__ == "__main__":
    Base.metadata.create_all(engine, tables=[Layout.__table__, History.__table__])
