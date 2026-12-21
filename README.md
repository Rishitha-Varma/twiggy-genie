# Twiggy Genie

An AI-powered food ordering platform that enables users
to discover restaurants, browse menus and place orders
through AI assistants using the Model Context Protocol.

## Features

- User registration and JWT authentication
- Personalized dietary preferences
- Allergen-aware food recommendations
- Restaurant and dish search
- Budget-aware cart management
- Secure order confirmation
- Additional approval for orders above INR 2000
- Simulated order tracking
- User-specific carts and orders

## Technology Stack

- Python
- FastAPI
- SQLite
- SQLAlchemy
- JWT
- Pytest
- MCP (planned)
- Groq (planned)
- React (planned)

## Dataset

- 120 restaurants
- 3000 dishes
- 6 cities
- 40 sample evaluation intents

## Backend Setup

1. Navigate to the backend directory.
2. Create and activate a virtual environment.
3. Install dependencies from requirements.txt.
4. Copy .env.example to .env.
5. Configure environment variables.
6. Run python seed.py.
7. Run python -m uvicorn main:app --reload.

## Testing

Run from the project root:

python -m pytest tests/test_backend.py -v

## Project Status

Day 1: Commerce backend implementation.

MCP server, AI agent, frontend and end-to-end
evaluation are under development.