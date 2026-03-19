# Requirements: Integration Test Infrastructure

## Overview

Add real-database integration tests alongside the existing mock-based unit tests. Integration tests exercise the full request lifecycle (HTTP → router → service → repository → PostgreSQL) with automatic data cleanup after each test.

## User Stories

### US-1: Run integration tests against a real database

**As a** developer
**I want to** run tests that hit a real PostgreSQL database
**So that** I can verify that queries, filters, soft deletes, pagination, and multi-tenancy work correctly end-to-end

#### Acceptance Criteria

WHEN integration tests are executed
THE SYSTEM SHALL connect to a real PostgreSQL database using the configured `DATABASE_URL`

WHEN integration tests are executed
THE SYSTEM SHALL create all database tables before the test session and drop them after

WHEN an integration test creates, updates, or deletes data
THE SYSTEM SHALL execute real SQL queries against the database (no mocks)

### US-2: Automatic data isolation between tests

**As a** developer
**I want** each test to start with a clean database state
**So that** tests do not depend on each other and can run in any order

#### Acceptance Criteria

WHEN a test completes (pass or fail)
THE SYSTEM SHALL rollback all data created during that test

WHEN tests run with `--random-order`
THE SYSTEM SHALL produce the same results regardless of execution order

WHEN a test queries data
THE SYSTEM SHALL only see data created within that test (plus seed data)

### US-3: Coexistence with unit tests

**As a** developer
**I want** integration tests to coexist with existing mock-based unit tests
**So that** both test suites can run together without conflicts

#### Acceptance Criteria

WHEN `uv run pytest` is executed
THE SYSTEM SHALL run both unit tests and integration tests successfully

WHEN integration fixtures are added to `tests/conftest.py`
THE SYSTEM SHALL not affect the behavior of existing unit test fixtures

### US-4: Selective test execution

**As a** developer
**I want to** run only integration tests or exclude them
**So that** I can get fast feedback from unit tests during development

#### Acceptance Criteria

WHEN a developer runs `uv run pytest tests/integration/`
THE SYSTEM SHALL execute only integration tests

WHEN a developer runs `uv run pytest -m "not integration"`
THE SYSTEM SHALL exclude integration tests

WHEN a developer runs `uv run pytest -m integration`
THE SYSTEM SHALL execute only integration tests

### US-5: Authenticated test context

**As a** developer
**I want** integration tests to have a pre-configured authenticated user and tenant
**So that** I can test tenantable endpoints without managing JWT tokens manually

#### Acceptance Criteria

WHEN an integration test uses the `integration_client` fixture
THE SYSTEM SHALL provide an HTTP client that uses the test's own seeded user and tenant IDs

WHEN the authenticated user's identity is needed
THE SYSTEM SHALL bypass JWT token creation/validation and inject the test-provided user ID directly

WHEN a tenantable endpoint is called
THE SYSTEM SHALL use the test-provided tenant ID for tenant-scoped operations

WHEN a test needs specific data preconditions
THE SYSTEM SHALL allow the test (or its fixtures) to insert data via `_test_session` without any implicit global seed data
