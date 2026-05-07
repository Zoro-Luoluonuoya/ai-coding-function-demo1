from fastapi import FastAPI, HTTPException, Depends, Query, Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from typing import Optional, List, Dict
import logging
import uvicorn

from database import get_db
from sqlalchemy.orm import Session
from schemas import (
    AuctionCreateDTO, 
    BidCreateDTO, 
    ErrorResponse, 
    AuctionResponse, 
    BidResponse
)
from business_logic import (
    AuctionService, 
    AuctionNotFoundException, 
    AuctionException
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Auction API - Python Backend",
    description="Python/FastAPI auction backend implementation",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health_check() -> Dict[str, str]:
    """Health check endpoint"""
    return {
        "status": "healthy",
        "backend": "python"
    }


@app.get("/api/auctions", response_model=List[AuctionResponse])
async def get_auctions(
    status: Optional[str] = Query(None),
    sort: Optional[str] = Query(None),
    db: Session = Depends(get_db)
) -> List[AuctionResponse]:
    """Get list of auctions with optional filtering and sorting"""
    try:
        service = AuctionService(db)
        auctions = service.get_auctions(status, sort)
        return [AuctionResponse.model_validate(auction) for auction in auctions]
    except AuctionException as e:
        logger.error(f"Error fetching auctions: {e}")
        raise e
    except Exception as e:
        logger.error(f"Unexpected error fetching auctions: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch auctions")


@app.post("/api/auctions", response_model=AuctionResponse, status_code=201)
async def create_auction(
    dto: AuctionCreateDTO,
    db: Session = Depends(get_db)
) -> AuctionResponse:
    """Create a new auction"""
    try:
        service = AuctionService(db)
        auction = service.create_auction(dto)
        return AuctionResponse.model_validate(auction)
    except Exception as e:
        logger.error(f"Error creating auction: {e}")
        raise HTTPException(
            status_code=400,
            detail=f"Failed to create auction: {str(e)}"
        )


@app.get("/api/auctions/{auction_id}", response_model=AuctionResponse)
async def get_auction(
    auction_id: str = Path(...),
    db: Session = Depends(get_db)
) -> AuctionResponse:
    """Get a specific auction by ID"""
    service = AuctionService(db)
    auction = service.get_auction(auction_id)
    return AuctionResponse.model_validate(auction)


@app.post("/api/auctions/{auction_id}/bid", response_model=BidResponse, status_code=201)
async def place_bid(
    auction_id: str = Path(...),
    dto: BidCreateDTO = ...,
    db: Session = Depends(get_db)
) -> BidResponse:
    """Place a bid on an auction"""
    try:
        service = AuctionService(db)
        bid = service.place_bid(auction_id, dto)
        return BidResponse.model_validate(bid)
    except AuctionException as e:
        logger.warning(f"Invalid bid attempt: {e.detail}")
        raise e


@app.get("/api/auctions/{auction_id}/bids", response_model=List[BidResponse])
async def get_bids(
    auction_id: str = Path(...),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
) -> List[BidResponse]:
    """Get bids for an auction"""
    service = AuctionService(db)
    bids = service.get_bids(auction_id, limit)
    return [BidResponse.model_validate(bid) for bid in bids]


@app.post("/api/auctions/{auction_id}/close", response_model=AuctionResponse)
async def close_auction(
    auction_id: str = Path(...),
    db: Session = Depends(get_db)
) -> AuctionResponse:
    """Close an auction"""
    service = AuctionService(db)
    auction = service.close_auction(auction_id)
    return AuctionResponse.model_validate(auction)


@app.delete("/api/reset")
async def reset_database(db: Session = Depends(get_db)) -> Dict[str, str]:
    """Reset the database"""
    try:
        service = AuctionService(db)
        service.reset_database()
        return {"message": "Database reset successfully"}
    except Exception as e:
        logger.error(f"Error resetting database: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to reset database"
        )


@app.exception_handler(AuctionNotFoundException)
async def handle_auction_not_found(_request, exc: AuctionNotFoundException):
    """Handle auction not found exceptions"""
    error = ErrorResponse(
        error="NOT_FOUND",
        message=exc.detail
    )
    return JSONResponse(
        status_code=404,
        content=error.model_dump(mode='json', exclude_none=True)
    )


@app.exception_handler(AuctionException)
async def handle_auction_exception(_request, exc: AuctionException):
    """Handle auction business logic exceptions"""
    error = ErrorResponse(
        error="AUCTION_ERROR",
        message=exc.detail
    )
    return JSONResponse(
        status_code=400,
        content=error.model_dump(mode='json', exclude_none=True)
    )


@app.exception_handler(ValidationError)
async def handle_validation_error(_request, exc: ValidationError):
    """Handle validation errors"""
    details = {}
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error['loc'])
        details[field] = error['msg']
    
    error = ErrorResponse(
        error="VALIDATION_ERROR",
        message="Invalid request data",
        details=details
    )
    return JSONResponse(
        status_code=400,
        content=error.model_dump(mode='json', exclude_none=True)
    )


@app.exception_handler(Exception)
async def handle_generic_exception(_request, exc: Exception):
    """Handle unexpected exceptions"""
    logger.error(f"Unexpected error: {exc}")
    error = ErrorResponse(
        error="INTERNAL_ERROR",
        message="An unexpected error occurred"
    )
    return JSONResponse(
        status_code=500,
        content=error.model_dump(mode='json', exclude_none=True)
    )


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
