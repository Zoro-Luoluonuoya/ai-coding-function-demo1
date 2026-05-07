package com.example.auction.repository;

import com.example.auction.model.Bid;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface BidRepository extends JpaRepository<Bid, String> {
    List<Bid> findByAuctionIdOrderByTimestampDesc(String auctionId, Pageable pageable);
    
    List<Bid> findByAuctionIdOrderByTimestampDesc(String auctionId);
}