package com.example.auction.dto;

import jakarta.validation.constraints.*;
import java.math.BigDecimal;

public class BidCreateDTO {
    @NotBlank(message = "Bidder ID is required")
    private String bidderId;
    
    @NotBlank(message = "Bidder name is required")
    private String bidderName;
    
    @NotNull(message = "Bid amount is required")
    @DecimalMin(value = "0.01", message = "Bid amount must be greater than 0")
    @Digits(integer = 8, fraction = 2, message = "Invalid bid amount format")
    private BigDecimal amount;
    
    // Getters and Setters
    public String getBidderId() { return bidderId; }
    public void setBidderId(String bidderId) { this.bidderId = bidderId; }
    
    public String getBidderName() { return bidderName; }
    public void setBidderName(String bidderName) { this.bidderName = bidderName; }
    
    public BigDecimal getAmount() { return amount; }
    public void setAmount(BigDecimal amount) { this.amount = amount; }
}