# Spec Delta

## ADDED Requirements

### Requirement: Stored Test Retrieval

The system SHALL return a stored test owned by the current user with its summary and
questions, without revealing correct options or reference answers, and SHALL respond `404`
for an unknown test or another user's test.

#### Scenario: Own test is returned

- **WHEN** an authenticated user requests a test they own
- **THEN** the system responds with `200` and a body containing the test identifier, the summary and the questions in their order

#### Scenario: Answers are withheld

- **WHEN** a stored test is returned for practice
- **THEN** the body carries no correct option index and no reference answer

#### Scenario: Another user's test

- **WHEN** the requested test belongs to a different user
- **THEN** the system responds with `404`

#### Scenario: Unknown test

- **WHEN** the requested test identifier does not exist
- **THEN** the system responds with `404`

#### Scenario: Reading needs no model

- **WHEN** the language model is unreachable or not configured
- **THEN** reading the stored test still succeeds

### Requirement: Derived Test

The system SHALL create a new, independent test from a non-empty subset of a stored test's
questions, preserving their order and answer data, and SHALL reject an empty, duplicated or
unknown selection with `422` without creating a test.

#### Scenario: Subset test is created

- **WHEN** an authenticated user requests a derived test with a subset of questions of a test they own
- **THEN** the system responds with `200` and a new test identifier whose questions are exactly the requested ones

#### Scenario: Order is preserved

- **WHEN** the requested questions appear in the source test in a different order than the request
- **THEN** the derived test presents them in the source order

#### Scenario: Answer data is copied but withheld

- **WHEN** the derived test is returned
- **THEN** the correct option of every multiple-choice question and the reference answer of every open question are stored with the new test and are not returned

#### Scenario: Empty selection

- **WHEN** the request selects no questions
- **THEN** the system responds with `422` and creates no test

#### Scenario: Duplicated question identifier

- **WHEN** the request names the same question twice
- **THEN** the system responds with `422` and creates no test

#### Scenario: Question outside the test

- **WHEN** the request names a question that does not belong to the source test
- **THEN** the system responds with `422` and creates no test

#### Scenario: Another user's test

- **WHEN** the source test belongs to a different user
- **THEN** the system responds with `404` and creates no test

#### Scenario: Source test is unchanged

- **WHEN** a derived test is created
- **THEN** the source test keeps its identifier, its questions and its order

#### Scenario: Deriving needs no model

- **WHEN** the language model is unreachable or not configured
- **THEN** creating the derived test still succeeds
