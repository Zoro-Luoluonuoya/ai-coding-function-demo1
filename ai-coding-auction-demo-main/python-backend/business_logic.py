from typing import List, Optional
from datetime import datetime, timedelta
from decimal import Decimal
from uuid import uuid4
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, and_
from fastapi import HTTPException
import logging

from models import Auction, Bid, AuctionStatus
from schemas import AuctionCreateDTO, BidCreateDTO

logger = logging.getLogger(__name__)


class AuctionNotFoundException(HTTPException):
    def __init__(self, auction_id: str):
        super().__init__(
            status_code=404,
            detail=f"Auction not found: {auction_id}"
        )


class AuctionException(HTTPException):
    def __init__(self, message: str):
        super().__init__(
            status_code=400,
            detail=message
        )


class AuctionService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_auction(self, dto: AuctionCreateDTO) -> Auction:
        """Create a new auction"""
        # Check if there's already an active auction
        existing_open_auction = self.db.query(Auction).filter(Auction.status == AuctionStatus.OPEN).first()
        if existing_open_auction:
            raise AuctionException("Cannot create auction: An active auction already exists")
        
        now = datetime.now()  # Use local time instead of UTC to match Java's LocalDateTime
        end_time = now + timedelta(minutes=dto.durationMinutes)
        
        auction = Auction(
            id=str(uuid4()),
            title=dto.title,
            description=dto.description,
            starting_price=dto.startingPrice,
            current_price=dto.startingPrice,
            minimum_increment=dto.minimumIncrement,
            status=AuctionStatus.OPEN,
            created_at=int(now.timestamp() * 1000),  # Store as milliseconds
            ends_at=int(end_time.timestamp() * 1000)  # Store as milliseconds
        )
        
        self.db.add(auction)
        self.db.commit()
        self.db.refresh(auction)
        return auction
    
    def get_auctions(self, status: Optional[str], sort: Optional[str]) -> List[Auction]:
        """Get auctions with filtering and sorting"""
        # Auto-close expired auctions
        self._auto_close_expired_auctions()
        
        query = self.db.query(Auction)
        
        if status:
            try:
                auction_status = AuctionStatus(status)
                query = query.filter(Auction.status == auction_status)
                
                if sort == "ending_soon" and auction_status == AuctionStatus.OPEN:
                    return query.order_by(asc(Auction.ends_at)).all()
                    
            except ValueError:
                raise AuctionException(f"Invalid status: {status}")
        
        if sort == "newest":
            return query.order_by(desc(Auction.created_at)).all()
        elif sort == "ending_soon":
            return query.filter(Auction.status == AuctionStatus.OPEN).order_by(asc(Auction.ends_at)).all()
        
        return query.order_by(desc(Auction.created_at)).all()
    
    def get_auction(self, auction_id: str) -> Auction:
        """Get a specific auction by ID"""
        self._auto_close_expired_auctions()
        
        auction = self.db.query(Auction).filter(Auction.id == auction_id).first()
        if not auction:
            raise AuctionNotFoundException(auction_id)
        return auction
    
    def place_bid(self, auction_id: str, dto: BidCreateDTO) -> Bid:
        """Place a bid on an auction"""
        auction = self.db.query(Auction).filter(Auction.id == auction_id).first()
        if not auction:
            raise AuctionNotFoundException(auction_id)
        
        bid = Bid(
            id=str(uuid4()),
            auction_id=auction_id,
            bidder_id=dto.bidderId,
            bidder_name=dto.bidderName,
            amount=dto.amount,
            timestamp=int(datetime.now().timestamp() * 1000)  # Store as milliseconds (local time)
        )
        
        validation_errors = []
        
        # Check if auction is open
        if auction.status != AuctionStatus.OPEN:
            validation_errors.append("Auction is closed")
        
        # Check if auction has ended (ends_at is in milliseconds)
        now_ms = int(datetime.now().timestamp() * 1000)  # Use local time
        if now_ms > auction.ends_at:
            validation_errors.append("Auction has ended")
            auction.status = AuctionStatus.CLOSED
        
        # Check minimum bid amount
        required_amount = Decimal(str(auction.current_price)) + Decimal(str(auction.minimum_increment))
        if dto.amount < required_amount:
            validation_errors.append(f"Bid must be at least ${required_amount:.2f}")
        
        if validation_errors:
            bid.is_valid = False
            bid.validation_error = "; ".join(validation_errors)
            self.db.add(bid)
            self.db.commit()
            raise AuctionException(bid.validation_error)
        
        # Valid bid - update auction
        bid.is_valid = True
        auction.current_price = dto.amount
        auction.highest_bidder_id = dto.bidderId
        auction.highest_bidder_name = dto.bidderName
        
        self.db.add(bid)
        self.db.commit()
        self.db.refresh(bid)
        return bid
    
    def get_bids(self, auction_id: str, limit: int) -> List[Bid]:
        """Get bids for an auction with pagination"""
        # Verify auction exists
        auction = self.db.query(Auction).filter(Auction.id == auction_id).first()
        if not auction:
            raise AuctionNotFoundException(auction_id)
        
        return (self.db.query(Bid)
                .filter(Bid.auction_id == auction_id)
                .order_by(desc(Bid.timestamp))
                .limit(limit)
                .all())
    
    def close_auction(self, auction_id: str) -> Auction:
        """Close an auction"""
        auction = self.db.query(Auction).filter(Auction.id == auction_id).first()
        if not auction:
            raise AuctionNotFoundException(auction_id)
        
        if auction.status != AuctionStatus.OPEN:
            raise AuctionException("Auction is already closed")
        
        auction.status = AuctionStatus.CLOSED
        self.db.commit()
        self.db.refresh(auction)
        return auction
    
    def reset_database(self):
        """Reset the database by deleting all data"""
        self.db.query(Bid).delete()
        self.db.query(Auction).delete()
        self.db.commit()
    
    def _auto_close_expired_auctions(self):
        """Auto-close auctions that have passed their end time"""
        now_ms = int(datetime.now().timestamp() * 1000)  # Use local time
        expired_auctions = (self.db.query(Auction)
                          .filter(and_(
                              Auction.status == AuctionStatus.OPEN,
                              Auction.ends_at <= now_ms
                          ))
                          .all())
        
        for auction in expired_auctions:
            auction.status = AuctionStatus.CLOSED
        
        if expired_auctions:
            self.db.commit()