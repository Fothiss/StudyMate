# Spec Delta

## ADDED Requirements

### Requirement: Practice From A Stored Test

The client SHALL let the user start practice from a stored test — all of its questions or
only the questions answered incorrectly — without requesting generation, and SHALL keep the
started test as the ordinary practice draft.

#### Scenario: Practice is retried in full

- **WHEN** the user activates the full retry control on an attempt
- **THEN** the practice page opens with every question of that attempt's test and no generation request is sent

#### Scenario: Only mistakes are retried

- **WHEN** the user activates retry only for the mistakes of an attempt that has incorrect answers
- **THEN** the practice page opens with exactly those questions and no generation request is sent

#### Scenario: Nothing to retry

- **WHEN** the attempt has no incorrect answers
- **THEN** the mistakes retry control is not offered

#### Scenario: Test cannot be read

- **WHEN** the API answers `404` while opening the stored test
- **THEN** the page shows a readable message and keeps the attempt breakdown visible

#### Scenario: Reload keeps the retry

- **WHEN** the page is reloaded while a retried test is in progress
- **THEN** the same test, the answers already given and the current question are restored without a new request

#### Scenario: Retry is submitted as a new attempt

- **WHEN** the user submits a retried test
- **THEN** a new attempt is stored and the earlier attempts remain unchanged
