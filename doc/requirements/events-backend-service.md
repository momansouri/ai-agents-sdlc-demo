# Requirements Document: Event Management Backend Service

## 1. Problem Statement

There is a need for a serverless backend service that enables applications to create and query events (sports or generic events) through a modern GraphQL API. The service should provide a scalable, cost-effective solution for event management without operational overhead.

## 2. Goals

- Build a GraphQL API using AWS AppSync for creating and querying events
- Store event data in DynamoDB with efficient query patterns
- Implement Lambda-based resolvers for business logic
- Provide a production-ready, serverless backend
- Ensure high availability and scalability without manual infrastructure management
- Keep implementation pragmatic and avoid unnecessary complexity

## 3. Non-Goals

- Authentication/authorization (out of scope for MVP)
- Event notifications or real-time subscriptions (future phase)
- Advanced analytics or reporting features
- Event search with full-text indexing
- Multi-tenant support
- Rate limiting or quotas

## 4. Assumptions

- Events are immutable after creation (no update operations)
- Query volume is moderate (< 1000 QPS)
- Event payload is small (< 1KB per record)
- Time-based queries (date range filtering) will be frequently requested
- Single AWS region deployment
- No complex relational data requirements

## 5. User Stories

- As an API consumer, I want to create a new event with basic details (title, description, date, type) so that events can be registered in the system
- As an API consumer, I want to query all events to see what events are available
- As an API consumer, I want to query events by date range so that I can find events happening in a specific time period
- As an API consumer, I want to query events by type (sports/generic) so that I can filter events by category

## 6. Acceptance Criteria

- [ ] GraphQL API is accessible and returns proper schema documentation
- [ ] Creating an event with valid data returns an event ID
- [ ] Querying events without filters returns all events
- [ ] Querying events by date range returns only events within the specified dates
- [ ] Querying events by type returns only events matching the specified type
- [ ] Invalid input to mutations returns descriptive error messages
- [ ] API responds within 200ms for typical queries
- [ ] DynamoDB tables are properly configured with appropriate throughput settings
- [ ] Lambda resolvers handle errors gracefully
- [ ] Stack deploys successfully via AWS CDK

## 7. High-Level Architecture

### Components
- **AppSync API**: GraphQL endpoint for client requests
- **Lambda Resolvers**: Compute layer for resolver logic (Query/Mutation handlers)
- **DynamoDB**: NoSQL database for event storage
- **IAM Roles**: Minimal permissions for Lambda to access DynamoDB

### Data Flow
```
Client → AppSync GraphQL API → Lambda Resolver → DynamoDB → Response
```

### AWS Services
- AWS AppSync (GraphQL API)
- AWS Lambda (Resolvers)
- Amazon DynamoDB (Data Store)
- AWS IAM (Access Control)
- AWS CDK (Infrastructure as Code)

## 8. Data Model

### Event Entity

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| id | String (UUID) | Yes | Unique event identifier (auto-generated) |
| title | String | Yes | Event title (max 255 characters) |
| description | String | No | Detailed event description (max 1000 characters) |
| type | String (enum) | Yes | Event type: `SPORTS` or `GENERIC` |
| startDate | String (ISO 8601) | Yes | Event start datetime |
| endDate | String (ISO 8601) | Yes | Event end datetime |
| location | String | No | Event location (max 255 characters) |
| createdAt | String (ISO 8601) | Yes | Record creation timestamp (auto-generated) |

### DynamoDB Design

**Table Name**: `events`

**Primary Key**: 
- Partition Key: `id` (String)

**Global Secondary Indexes**:
- **GSI-1**: Partition Key: `type`, Sort Key: `startDate` (for filtering by type and date range)

**Billing Mode**: PAY_PER_REQUEST (simple, cost-effective for variable workloads)

## 9. API Design (GraphQL)

```graphql
scalar DateTime
scalar UUID

enum EventType {
  SPORTS
  GENERIC
}

type Event {
  id: UUID!
  title: String!
  description: String
  type: EventType!
  startDate: DateTime!
  endDate: DateTime!
  location: String
  createdAt: DateTime!
}

input CreateEventInput {
  title: String!
  description: String
  type: EventType!
  startDate: DateTime!
  endDate: DateTime!
  location: String
}

input QueryEventsByDateInput {
  type: EventType
  startDateFrom: DateTime
  startDateTo: DateTime
}

type Query {
  """Get all events"""
  listEvents: [Event!]!
  
  """Get events by date range and optional type filter"""
  queryEventsByDate(input: QueryEventsByDateInput!): [Event!]!
  
  """Get a specific event by ID"""
  getEvent(id: UUID!): Event
}

type Mutation {
  """Create a new event"""
  createEvent(input: CreateEventInput!): Event!
}

schema {
  query: Query
  mutation: Mutation
}
```

## 10. Implementation Approach

### Lambda Resolvers
- `Query.listEvents`: Scan table (with GSI optimization)
- `Query.queryEventsByDate`: Query GSI with type and date range filters
- `Query.getEvent`: Get single item by ID
- `Mutation.createEvent`: Put item with auto-generated UUID and timestamp

### Validation
- Title and description length validation
- DateTime validation (endDate > startDate)
- Type enum validation
- Required field validation at mutation level

### Error Handling
- Return GraphQL error objects for client errors
- Log unexpected errors for monitoring
- Distinguish between validation errors and system errors

## 11. Success Metrics

- API response time < 200ms (p95)
- DynamoDB consumed capacity < 10 RCU/WCU on average
- Query latency for date-range filters < 150ms
- Error rate < 0.1%
- 100% query success rate for valid inputs

## 12. Timeline

- **Phase 1 (MVP)**: Core CRUD + basic queries (1-2 weeks)
- **Phase 2 (Future)**: Subscriptions, advanced filtering, caching
- **Phase 3 (Future)**: Analytics, event search, notifications

## 13. Deployment

- Infrastructure deployed via AWS CDK (Python)
- Unit tests for all Lambda resolvers
- Automated deployment pipeline (GitHub Actions / AWS CodePipeline)
- CloudWatch monitoring and alarms
