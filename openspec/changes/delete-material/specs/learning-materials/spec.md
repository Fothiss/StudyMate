# Spec Delta

## ADDED Requirements

### Requirement: Material Deletion

The system SHALL delete a material owned by the current user together with its stored file,
its tests and their questions, and its attempts with their answers, and SHALL respond `404`
for an unknown material or another user's material.

#### Scenario: Own material is deleted

- **WHEN** an authenticated user deletes a material they own
- **THEN** the system responds with `204` and the material is absent from the user's material list and card

#### Scenario: Related data is deleted

- **WHEN** a material that has tests and attempts is deleted
- **THEN** its tests, questions, options, reference answers, attempts and answers no longer exist

#### Scenario: File is removed

- **WHEN** a material is deleted
- **THEN** the stored file of that material is removed from storage

#### Scenario: Another user's material

- **WHEN** the material belongs to a different user
- **THEN** the system responds with `404` and neither the material nor its data is deleted

#### Scenario: Unknown material

- **WHEN** the material identifier does not exist
- **THEN** the system responds with `404`

#### Scenario: Repeated deletion

- **WHEN** the same material is deleted twice
- **THEN** the second request responds with `404`

#### Scenario: Deletion needs no model

- **WHEN** the language model is unreachable or not configured
- **THEN** deleting the material still succeeds
