# Spec Delta

## ADDED Requirements

### Requirement: Material Text Preview

The system SHALL return the text extracted from a material owned by the current user together
with an estimate of its size in tokens, and SHALL respond `404` for an unknown material or
another user's material.

#### Scenario: Own text is returned

- **WHEN** an authenticated user requests the text of a material they own
- **THEN** the system responds with `200` and the text that generation uses for that material

#### Scenario: Size is reported

- **WHEN** the text of a material is returned
- **THEN** the response includes a token estimate for that text

#### Scenario: Another user's material

- **WHEN** the requested material belongs to a different user
- **THEN** the system responds with `404`

#### Scenario: Unknown material

- **WHEN** the requested material identifier does not exist
- **THEN** the system responds with `404`

#### Scenario: Reading needs no model

- **WHEN** the language model is unreachable or not configured
- **THEN** reading the material text still succeeds
