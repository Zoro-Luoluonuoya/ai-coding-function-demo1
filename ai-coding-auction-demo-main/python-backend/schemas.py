from pydantic import BaseModel, Field, field_validator, ConfigDict, field_serializer
from decimal import Decimal
from datetime import datetime
from typing import Optional, Dict, Any, List, Union
from enum import Enum


class AuctionStatus(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"


class AuctionCreateDTO(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, description="Title is required")
    description: str = Field(..., min_length=1, max_length=1000, description="Description is required")
    startingPrice: Decimal = Field(..., gt=0, decimal_places=2, description="Starting price must be greater than 0")
    minimumIncrement: Decimal = Field(..., gt=0, decimal_places=2, description="Minimum increment must be greater than 0")
    durationMinutes: int = Field(..., ge=1, description="Duration must be at least 1 minute")
    
    @field_validator('startingPrice', 'minimumIncrement')
    @classmethod
    def validate_decimal_format(cls, v):
        if v is not None:
            # Ensure max 8 integer digits and 2 decimal places
            str_val = str(v)
            if '.' in str_val:
                integer_part, decimal_part = str_val.split('.')
                if len(integer_part) > 8 or len(decimal_part) > 2:
                    raise ValueError("Invalid price format")
        return v


class BidCreateDTO(BaseModel):
    bidderId: str = Field(..., min_length=1, description="Bidder ID is required")
    bidderName: str = Field(..., min_length=1, description="Bidder name is required")
    amount: Decimal = Field(..., gt=0, decimal_places=2, description="Bid amount must be greater than 0")
    
    @field_validator('amount')
    @classmethod
    def validate_decimal_format(cls, v):
        if v is not None:
            str_val = str(v)
            if '.' in str_val:
                integer_part, decimal_part = str_val.split('.')
                if len(integer_part) > 8 or len(decimal_part) > 2:
                    raise ValueError("Invalid bid amount format")
        return v


class ErrorResponse(BaseModel):
    error: str
    message: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    details: Optional[Dict[str, Any]] = None
    
    @field_serializer('timestamp')
    def serialize_datetime(self, dt: datetime) -> str:
        return dt.isoformat() if dt else None


class AuctionResponse(BaseModel):
    id: str
    title: str
    description: str
    startingPrice: Decimal = Field(alias="starting_price")
    currentPrice: Decimal = Field(alias="current_price")
    minimumIncrement: Decimal = Field(alias="minimum_increment")
    highestBidderId: Optional[str] = Field(None, alias="highest_bidder_id")
    highestBidderName: Optional[str] = Field(None, alias="highest_bidder_name")
    status: AuctionStatus
    createdAt: Union[int, datetime] = Field(alias="created_at")  # Accept int (milliseconds) from DB
    endsAt: Union[int, datetime] = Field(alias="ends_at")  # Accept int (milliseconds) from DB
    
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )
    
    @field_validator('createdAt', 'endsAt', mode='before')
    @classmethod
    def convert_timestamp(cls, v):
        """Convert milliseconds to datetime for API response"""
        if isinstance(v, int):
            # Use fromtimestamp (local time) instead of utcfromtimestamp to match Java's LocalDateTime
            return datetime.fromtimestamp(v / 1000.0)
        return v


class BidResponse(BaseModel):
    id: str
    auctionId: str = Field(alias="auction_id")
    bidderId: str = Field(alias="bidder_id")
    bidderName: str = Field(alias="bidder_name")
    amount: Decimal
    timestamp: Union[int, datetime]  # Accept int (milliseconds) from DB
    isValid: bool = Field(alias="is_valid")
    validationError: Optional[str] = Field(None, alias="validation_error")
    
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True
    )
    
    @field_validator('timestamp', mode='before')
    @classmethod
    def convert_timestamp(cls, v):
        """Convert milliseconds to datetime for API response"""
        if isinstance(v, int):
            # Use fromtimestamp (local time) instead of utcfromtimestamp to match Java's LocalDateTime
            return datetime.fromtimestamp(v / 1000.0)
        return v