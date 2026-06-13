# AI Agent-Based SDLC Demo

A demonstration of AI agent-based solutions for the full software development lifecycle.

## Project Structure

- `src/` - Source code
- `tests/` - Test files
- `doc/` - Documentation
  - `requirements/` - Requirements documentation

## Getting Started

1. Create and activate a Python 3.11 virtual environment.
2. Install runtime dependencies with `pip install -r requirements.txt`.
3. Install test dependencies with `pip install -r requirements-dev.txt`.
4. Run the unit test suite with `pytest`.
5. Synthesize the CDK stack with `cdk synth`.

## Implemented Demo

This repository now includes a minimal serverless event backend that matches the requirements in `doc/requirements/events-backend-service.md`:

- AWS AppSync GraphQL API
- Lambda resolver for create and query operations
- DynamoDB table with a `type-startDate-index` GSI
- Pytest coverage for resolver behavior and CDK template wiring

## Features

- Create events through GraphQL
- Query all events
- Query events by date range and optional type
- Get a single event by ID
- Deploy infrastructure with AWS CDK

## Contributing

[Add contribution guidelines here]
