package com.example.auction.repository;

import com.example.auction.model.Auction;
import com.example.auction.model.AuctionStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

import java.time.LocalDateTime;
import java.util.List;

@Repository
public interface AuctionRepository extends JpaRepository<Auction, String> {
    List<Auction> findByStatus(AuctionStatus status);
    
    List<Auction> findByStatusOrderByEndsAtAsc(AuctionStatus status);
    
    List<Auction> findAllByOrderByCreatedAtDesc();
    
    @Query("SELECT a FROM Auction a WHERE a.status = 'OPEN' AND a.endsAt <= :now")
    List<Auction> findExpiredAuctions(LocalDateTime now);
    
    boolean existsByStatus(AuctionStatus status);
}