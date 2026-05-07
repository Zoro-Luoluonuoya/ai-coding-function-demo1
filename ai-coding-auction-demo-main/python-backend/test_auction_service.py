import pytest
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import Mock, MagicMock, patch, ANY
from uuid import uuid4

from business_logic import AuctionService, AuctionException, AuctionNotFoundException
from models import Auction, AuctionStatus, Bid
from schemas import AuctionCreateDTO, BidCreateDTO


@pytest.fixture
def mock_db():
    """Create a mock database session"""
    db = MagicMock()
    return db


@pytest.fixture
def auction_service(mock_db):
    """Create an AuctionService instance with a mock database"""
    return AuctionService(mock_db)


@pytest.fixture
def create_dto():
    """Create a sample AuctionCreateDTO"""
    return AuctionCreateDTO(
        title="Test Auction",
        description="Test Description",
        startingPrice=Decimal("100.00"),
        minimumIncrement=Decimal("10.00"),
        durationMinutes=60
    )


@pytest.fixture
def test_auction():
    """Create a sample Auction object"""
    now = datetime.now()
    return Auction(
        id="test-id",
        title="Test Auction",
        description="Test Description",
        starting_price=Decimal("100.00"),
        current_price=Decimal("100.00"),
        minimum_increment=Decimal("10.00"),
        status=AuctionStatus.OPEN,
        created_at=int(now.timestamp() * 1000),
        ends_at=int((now + timedelta(minutes=60)).timestamp() * 1000)
    )


class TestCreateAuction:
    def test_create_auction_success(self, auction_service, mock_db, create_dto):
        """Test successful auction creation"""
        # Arrange
        mock_db.query().filter().first.return_value = None  # No existing open auction
        mock_db.add = Mock()
        mock_db.commit = Mock()
        mock_db.refresh = Mock()
        
        # Act
        with patch('business_logic.uuid4', return_value='generated-id'):
            result = auction_service.create_auction(create_dto)
        
        # Assert
        assert result.title == "Test Auction"
        assert result.description == "Test Description"
        assert result.starting_price == Decimal("100.00")
        assert result.current_price == Decimal("100.00")
        assert result.status == AuctionStatus.OPEN
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()

    def test_create_auction_fails_when_active_auction_exists(self, auction_service, mock_db, create_dto, test_auction):
        """Test that auction creation fails when an active auction already exists"""
        # Arrange
        mock_db.query().filter().first.return_value = test_auction  # Existing open auction
        
        # Act & Assert
        with pytest.raises(AuctionException) as exc_info:
            auction_service.create_auction(create_dto)
        
        assert "Cannot create auction: An active auction already exists" in str(exc_info.value.detail)
        mock_db.add.assert_not_called()
        mock_db.commit.assert_not_called()


class TestGetAuctions:
    def test_get_auctions_with_status_filter(self, auction_service, mock_db, test_auction):
        """Test getting auctions with status filter"""
        # Arrange
        # Setup for auto-close check
        expired_query = MagicMock()
        expired_query.filter.return_value.all.return_value = []  # No expired auctions
        
        # Setup for actual query with status filter
        main_query = MagicMock()
        main_query.filter.return_value.order_by.return_value.all.return_value = [test_auction]
        
        # Configure mock_db.query() to return different mocks for different calls
        mock_db.query.side_effect = [expired_query, main_query]
        
        # Act
        result = auction_service.get_auctions("OPEN", None)
        
        # Assert
        assert len(result) == 1
        assert result[0].id == "test-id"

    def test_get_auctions_with_invalid_status(self, auction_service, mock_db):
        """Test getting auctions with invalid status raises exception"""
        # Arrange
        mock_db.query().filter().all.return_value = []  # No expired auctions
        
        # Act & Assert
        with pytest.raises(AuctionException) as exc_info:
            auction_service.get_auctions("INVALID", None)
        
        assert "Invalid status: INVALID" in str(exc_info.value.detail)

    def test_get_auctions_sort_by_newest(self, auction_service, mock_db, test_auction):
        """Test getting auctions sorted by newest"""
        # Arrange
        mock_db.query().filter().all.return_value = []  # No expired auctions
        mock_db.query().order_by().all.return_value = [test_auction]
        
        # Act
        result = auction_service.get_auctions(None, "newest")
        
        # Assert
        assert len(result) == 1
        mock_db.query().order_by.assert_called()

    def test_get_auctions_sort_by_ending_soon(self, auction_service, mock_db, test_auction):
        """Test getting auctions sorted by ending soon"""
        # Arrange
        mock_db.query().filter().all.return_value = []  # No expired auctions
        mock_db.query().filter().order_by().all.return_value = [test_auction]
        
        # Act
        result = auction_service.get_auctions(None, "ending_soon")
        
        # Assert
        assert len(result) == 1


class TestGetAuction:
    def test_get_auction_success(self, auction_service, mock_db, test_auction):
        """Test successfully getting an auction by ID"""
        # Arrange
        mock_db.query().filter().all.return_value = []  # No expired auctions
        mock_db.query().filter().first.return_value = test_auction
        
        # Act
        result = auction_service.get_auction("test-id")
        
        # Assert
        assert result is not None
        assert result.id == "test-id"

    def test_get_auction_not_found(self, auction_service, mock_db):
        """Test getting non-existent auction raises exception"""
        # Arrange
        mock_db.query().filter().all.return_value = []  # No expired auctions
        mock_db.query().filter().first.return_value = None
        
        # Act & Assert
        with pytest.raises(AuctionNotFoundException) as exc_info:
            auction_service.get_auction("non-existent")
        
        assert "Auction not found: non-existent" in str(exc_info.value.detail)


class TestPlaceBid:
    def test_place_bid_valid(self, auction_service, mock_db, test_auction):
        """Test placing a valid bid"""
        # Arrange
        bid_dto = BidCreateDTO(
            bidderId="bidder-1",
            bidderName="John Doe",
            amount=Decimal("110.00")
        )
        
        mock_db.query().filter().first.return_value = test_auction
        mock_db.add = Mock()
        mock_db.commit = Mock()
        mock_db.refresh = Mock()
        
        # Act
        with patch('business_logic.uuid4', return_value='bid-id'):
            result = auction_service.place_bid("test-id", bid_dto)
        
        # Assert
        assert result.bidder_id == "bidder-1"
        assert result.bidder_name == "John Doe"
        assert result.amount == Decimal("110.00")
        assert result.is_valid is True
        assert result.validation_error is None
        assert test_auction.current_price == Decimal("110.00")
        assert test_auction.highest_bidder_id == "bidder-1"
        assert test_auction.highest_bidder_name == "John Doe"
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()

    def test_place_bid_too_low(self, auction_service, mock_db, test_auction):
        """Test placing a bid that's too low"""
        # Arrange
        bid_dto = BidCreateDTO(
            bidderId="bidder-1",
            bidderName="John Doe",
            amount=Decimal("105.00")  # Less than required 110.00
        )
        
        mock_db.query().filter().first.return_value = test_auction
        mock_db.add = Mock()
        mock_db.commit = Mock()
        
        # Act & Assert
        with patch('business_logic.uuid4', return_value='bid-id'):
            with pytest.raises(AuctionException) as exc_info:
                auction_service.place_bid("test-id", bid_dto)
        
        assert "Bid must be at least $110.00" in str(exc_info.value.detail)
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()

    def test_place_bid_auction_closed(self, auction_service, mock_db, test_auction):
        """Test placing a bid on a closed auction"""
        # Arrange
        test_auction.status = AuctionStatus.CLOSED
        bid_dto = BidCreateDTO(
            bidderId="bidder-1",
            bidderName="John Doe",
            amount=Decimal("110.00")
        )
        
        mock_db.query().filter().first.return_value = test_auction
        mock_db.add = Mock()
        mock_db.commit = Mock()
        
        # Act & Assert
        with patch('business_logic.uuid4', return_value='bid-id'):
            with pytest.raises(AuctionException) as exc_info:
                auction_service.place_bid("test-id", bid_dto)
        
        assert "Auction is closed" in str(exc_info.value.detail)
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()

    def test_place_bid_auction_expired(self, auction_service, mock_db, test_auction):
        """Test placing a bid on an expired auction"""
        # Arrange
        # Set auction to have ended 10 minutes ago
        past_time = datetime.now() - timedelta(minutes=10)
        test_auction.ends_at = int(past_time.timestamp() * 1000)
        
        bid_dto = BidCreateDTO(
            bidderId="bidder-1",
            bidderName="John Doe",
            amount=Decimal("110.00")
        )
        
        mock_db.query().filter().first.return_value = test_auction
        mock_db.add = Mock()
        mock_db.commit = Mock()
        
        # Act & Assert
        with patch('business_logic.uuid4', return_value='bid-id'):
            with pytest.raises(AuctionException) as exc_info:
                auction_service.place_bid("test-id", bid_dto)
        
        assert "Auction has ended" in str(exc_info.value.detail)
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called_once()


class TestGetBids:
    def test_get_bids_success(self, auction_service, mock_db, test_auction):
        """Test successfully getting bids for an auction"""
        # Arrange
        bid1 = Bid(
            id="bid-1",
            auction_id="test-id",
            bidder_id="bidder-1",
            amount=Decimal("110.00")
        )
        bid2 = Bid(
            id="bid-2",
            auction_id="test-id",
            bidder_id="bidder-2",
            amount=Decimal("120.00")
        )
        
        mock_db.query().filter().first.return_value = test_auction
        mock_db.query().filter().order_by().limit().all.return_value = [bid2, bid1]
        
        # Act
        result = auction_service.get_bids("test-id", 10)
        
        # Assert
        assert len(result) == 2
        assert result[0].id == "bid-2"
        assert result[1].id == "bid-1"

    def test_get_bids_auction_not_found(self, auction_service, mock_db):
        """Test getting bids for non-existent auction raises exception"""
        # Arrange
        mock_db.query().filter().first.return_value = None
        
        # Act & Assert
        with pytest.raises(AuctionNotFoundException) as exc_info:
            auction_service.get_bids("non-existent", 10)
        
        assert "Auction not found: non-existent" in str(exc_info.value.detail)


class TestCloseAuction:
    def test_close_auction_success(self, auction_service, mock_db, test_auction):
        """Test successfully closing an auction"""
        # Arrange
        mock_db.query().filter().first.return_value = test_auction
        mock_db.commit = Mock()
        mock_db.refresh = Mock()
        
        # Act
        result = auction_service.close_auction("test-id")
        
        # Assert
        assert result is not None
        assert result.status == AuctionStatus.CLOSED
        mock_db.commit.assert_called_once()
        mock_db.refresh.assert_called_once()

    def test_close_auction_already_closed(self, auction_service, mock_db, test_auction):
        """Test closing an already closed auction raises exception"""
        # Arrange
        test_auction.status = AuctionStatus.CLOSED
        mock_db.query().filter().first.return_value = test_auction
        
        # Act & Assert
        with pytest.raises(AuctionException) as exc_info:
            auction_service.close_auction("test-id")
        
        assert "Auction is already closed" in str(exc_info.value.detail)
        mock_db.commit.assert_not_called()


class TestAutoCloseExpiredAuctions:
    def test_auto_close_expired_auctions(self, auction_service, mock_db):
        """Test auto-closing expired auctions"""
        # Arrange
        expired_auction = Auction(
            id="expired-id",
            status=AuctionStatus.OPEN,
            ends_at=int((datetime.now() - timedelta(minutes=10)).timestamp() * 1000)
        )
        
        mock_db.query().filter().all.return_value = [expired_auction]
        mock_db.query().order_by().all.return_value = []
        mock_db.commit = Mock()
        
        # Act
        auction_service.get_auctions(None, None)
        
        # Assert
        assert expired_auction.status == AuctionStatus.CLOSED
        mock_db.commit.assert_called()


class TestResetDatabase:
    def test_reset_database(self, auction_service, mock_db):
        """Test resetting the database"""
        # Arrange
        mock_db.query().delete.return_value = None
        mock_db.commit = Mock()
        
        # Act
        auction_service.reset_database()
        
        # Assert
        assert mock_db.query().delete.call_count == 2  # Called for both Bid and Auction
        mock_db.commit.assert_called_once()