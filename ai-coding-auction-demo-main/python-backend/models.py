from enum import Enum
from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from uuid import uuid4
from sqlalchemy import Column, String, Enum as SQLEnum, DECIMAL, Boolean, ForeignKey, Text, BigInteger
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class AuctionStatus(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"


class Auction(Base):
    __tablename__ = "auctions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    starting_price = Column(DECIMAL(10, 2), nullable=False)
    current_price = Column(DECIMAL(10, 2), nullable=False)
    minimum_increment = Column(DECIMAL(10, 2), nullable=False)
    highest_bidder_id = Column(String, nullable=True)
    highest_bidder_name = Column(String, nullable=True)
    status = Column(SQLEnum(AuctionStatus), nullable=False, default=AuctionStatus.OPEN)
    # Store as BigInteger (milliseconds since epoch) for Java/Python compatibility
    created_at = Column(BigInteger, nullable=False)
    ends_at = Column(BigInteger, nullable=False)
    
    bids = relationship("Bid", back_populates="auction", cascade="all, delete-orphan")


class Bid(Base):
    __tablename__ = "bids"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    auction_id = Column(String, ForeignKey("auctions.id"), nullable=False)
    bidder_id = Column(String, nullable=False)
    bidder_name = Column(String, nullable=False)
    amount = Column(DECIMAL(10, 2), nullable=False)
    # Store as BigInteger (milliseconds since epoch) for Java/Python compatibility
    timestamp = Column(BigInteger, nullable=False)
    is_valid = Column(Boolean, nullable=False, default=True)
    validation_error = Column(String, nullable=True)
    
    auction = relationship("Auction", back_populates="bids")