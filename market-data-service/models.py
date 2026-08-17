from sqlalchemy import Column, BigInteger, String, Numeric, DateTime, Index
from database import Base

class StockCandle(Base):
    __tablename__ = "stock_candles"

    id = Column(BigInteger, primary key=True, autoincrement=True)
    symbol = Column(String(15), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    open = Column(Numeric(10, 2), nullable=False)
    high = Column(Numeric(10, 2), nullable=False)
    low = Column(Numeric(10, 2), nullable=False)
    close = Column(Numeric(10, 2), nullable=False)
    volume = Column(BigInteger, default=0)

# Add compound index for fast symbol timeline retrieval
Index("idx_symbol_timestamp_desc", StockCandle.symbol, StockCandle.timestamp.desc())
