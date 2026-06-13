# Copilot Instructions

Instructions for Copilot behavior in this project.

## Project Overview

This project is an AWS CDK application written in Python that manages cloud infrastructure as code. The project follows AWS best practices and Python PEP8 standards.

## Technology Stack

- **Language**: Python 3.9+
- **Framework**: AWS CDK (Cloud Development Kit)
- **Testing**: pytest with unit tests for all constructs
- **Code Standards**: PEP8, Black formatter, flake8 linter
- **AWS Services**: Core CDK constructs and patterns

## General Guidelines

1. **Code Style**:
   - Follow PEP8 standards strictly
   - Use Black formatter for consistency (line length: 88 characters)
   - Use meaningful variable and function names
   - Add docstrings to all classes and functions
   - Use type hints where applicable

2. **AWS CDK Best Practices**:
   - Use construct composition and reusable constructs
   - Follow the single responsibility principle for each construct
   - Use aspects for cross-cutting concerns (tags, policies, etc.)
   - Implement proper error handling and validation
   - Use L2/L3 constructs over L1 constructs when possible
   - Tag all resources appropriately for cost tracking and organization

3. **Testing**:
   - Write unit tests for all constructs using pytest
   - Aim for >80% code coverage
   - Test construct instantiation and properties
   - Test stack outputs and exports
   - Mock external dependencies

4. **Project Structure**:
   - Organize stacks by logical domain/feature in `/src`
   - Place tests parallel to source in `/tests`
   - Use meaningful stack and construct class names
   - Keep constructs modular and reusable

## Project-Specific Context

### Coding Standards

- **Python Version**: 3.9 or higher
- **Formatter**: Black (88 char line length)
- **Linter**: flake8 + pylint
- **Type Checking**: mypy for type validation
- **Imports**: Organize imports (stdlib, third-party, local)

### AWS CDK Patterns

- Use stacks as logical deployable units
- Implement constructs for reusable infrastructure components
- Use context values for environment-specific configuration
- Implement proper IAM policies (principle of least privilege)
- Use L2/L3 constructs for better abstractions
- Leverage CDK Assertions for testing construct outputs

### Testing Patterns

- Use `aws_cdk.assertions` for construct testing
- Test stack synthesis and template generation
- Validate resource properties and configurations
- Mock external dependencies and services
- Use parametrized tests for multiple scenarios

### Documentation

- Add README.md files in construct folders
- Document construct parameters and usage
- Include examples for complex constructs
- Document stack dependencies and relationships

## Code Generation Preferences

When generating code:
- Include type hints for function parameters and returns
- Add comprehensive docstrings (Google or NumPy style)
- Use constants for magic strings and numbers
- Implement proper error handling with informative messages
- Follow AWS security best practices (no hardcoded secrets)
- Include unit tests alongside implementation
