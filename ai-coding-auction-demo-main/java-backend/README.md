# Java Backend - Spring Boot Auction System

## Setup

```bash
mvn clean install
mvn spring-boot:run
```

## Key Files

- `AuctionController.java` - REST API endpoints
- `AuctionService.java` - Business logic
- `Auction.java`, `Bid.java` - JPA entities
- `AuctionRepository.java`, `BidRepository.java` - Data access
- DTOs - Data transfer objects with validation

## Features

- Strong typing with compile-time safety
- BigDecimal for precise monetary calculations
- Bean Validation (JSR-303) annotations
- SQLite database with Spring Data JPA
- Explicit exception handling

## Type Safety Benefits

This implementation showcases Java's type safety advantages:
- Compile-time type checking prevents runtime errors
- No implicit type coercion
- BigDecimal ensures decimal precision
- Validation annotations enforce constraints
- Null safety through explicit handling