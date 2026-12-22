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

## MCP Server and Genie AI Agent

### Implemented Features

- Streamable HTTP MCP server.
- Bearer token authentication.
- 13 MCP commerce tools.
- Groq GPT-OSS-20B integration.
- Natural-language food search and ordering.
- Multi-turn conversations.
- User-specific conversation sessions.
- Dietary and allergen restrictions.
- Budget approval workflow.
- Two-stage confirmation for orders above ₹2,000.
- Order tracking and cancellation.
- Tool execution traces.
- Token consumption and latency metrics.
- Prompt injection mitigation.

### Evaluation Findings

#### Finding 1: High-Value Cart Addition

The agent initially treated the user's budget as a strict restriction and refused explicitly requested cart additions.

**Solution:** Updated the system prompt and MCP tool descriptions to distinguish cart additions from order placement.

**Observed result:** Successfully placed an order worth ₹2,401.

#### Finding 2: Incorrect Search Parameters

The agent searched for the phrase "spicy dosa" instead of separating the dish name and spice preference.

**Solution:** Updated search instructions to use the dish name as the query and spice level as a separate filter.

**Retest status:** Pending verification.

#### Finding 3: Order Confirmation Failure

The language model incorrectly reported that order placement was unavailable.

**Solution:** Implemented deterministic checkout and confirmation handling through a Python confirmation controller.

**Observed results:**

- Successful order placement of ₹544.
- Successful order placement of ₹2,401.
- Zero LLM tokens consumed during order placement.
- Observed order placement latencies of 0.14 and 0.07 seconds.

### Safety Architecture

The language model cannot directly execute order placement. The confirmation controller handles explicit user approval and invokes the MCP order placement tool.

The backend validates confirmation IDs, expiration, cart contents, dietary preferences, allergens and budget approvals.

### Current Limitations

- Conversation sessions are stored in memory.
- Streaming chat responses are pending.
- External MCP approval interoperability requires further implementation.
- Complete security and integration testing remains to be verified.
- Public deployment is pending.