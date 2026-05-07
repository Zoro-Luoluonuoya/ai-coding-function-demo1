# Python Backend - FastAPI Auction System

## Setup

```bash
pip install -r requirements.txt
python main.py
```

## Key Files

- `main.py` - FastAPI application and routes
- `models.py` - SQLAlchemy ORM models
- `schemas.py` - Pydantic validation schemas
- `business_logic.py` - Auction business logic
- `database.py` - Database configuration

## Features

- Dynamic typing with runtime validation
- Decimal type for monetary precision
- SQLite database with SQLAlchemy ORM
- Pydantic for request/response validation

## API Documentation

When running, visit http://localhost:8000/docs for interactive API documentation.

## Type Safety Considerations

This implementation demonstrates Python's approach to type safety:
- Type hints are used but not enforced at runtime
- Pydantic provides runtime validation
- Potential for type coercion issues
- Decimal type prevents floating-point errors when used correctly