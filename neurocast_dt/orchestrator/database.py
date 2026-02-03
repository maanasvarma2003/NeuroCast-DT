from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import datetime
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/neurocast_db")

# Better fallback logic
try:
    if "postgresql" in DATABASE_URL:
        # Check if port 5432 is even open before trying to create engine
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('localhost', 5432))
        sock.close()
        if result != 0:
            raise Exception("Postgres port not open")
    engine = create_engine(DATABASE_URL)
    # Test connection
    with engine.connect() as conn:
        pass
except Exception as e:
    print(f"PostgreSQL connection failed ({e}), falling back to SQLite.")
    DATABASE_URL = "sqlite:///D:/capstone/neurocast.db"
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class MarketStateRecord(Base):
    __tablename__ = "market_states"
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    regime = Column(String)
    probs = Column(JSON)
    sensex_price = Column(Float)
    z_twin_vector = Column(JSON) # Store as list

class SimulationRecord(Base):
    __tablename__ = "simulations"
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    num_paths = Column(Integer)
    horizon = Column(Integer)
    shock = Column(Float, nullable=True)
    results = Column(JSON) # Store paths

def init_db():
    Base.metadata.create_all(bind=engine)

if __name__ == "__main__":
    init_db()
    print("Database initialized.")
