# Spec Delta

## ADDED Requirements

### Requirement: Mistake Listing

The system SHALL return, grouped by material and without calling the language model, every
question whose most recent answer by the current user was incorrect, reporting the answer
given, the correct option or reference answer, and the number of attempts that failed it.

#### Scenario: Mistakes are grouped by material

- **WHEN** the user has incorrect answers in attempts over two materials
- **THEN** the response groups them under each material with its title

#### Scenario: Incorrect multiple-choice question is listed

- **WHEN** the latest answer to a multiple-choice question does not match the stored correct option
- **THEN** the question is listed with the option the user chose and the correct option

#### Scenario: Unanswered multiple-choice question is listed

- **WHEN** the latest attempt left a multiple-choice question unanswered
- **THEN** the question is listed as unanswered and still counts as a mistake

#### Scenario: Low-scored open answer is listed

- **WHEN** the latest answer to an open question has a stored score below 60 out of 100
- **THEN** the question is listed with the answer given and the reference answer

#### Scenario: Unevaluated open answer is not a mistake

- **WHEN** an open answer has never been evaluated by the model
- **THEN** its question is not listed until a score is stored

#### Scenario: A fixed mistake disappears

- **WHEN** a later attempt answers a previously failed question correctly
- **THEN** the question is absent from the response even though earlier attempts failed it

#### Scenario: Repeated failure is reported once

- **WHEN** the same question was answered incorrectly in several attempts
- **THEN** it appears once with the latest wrong answer and the number of failed attempts

#### Scenario: Empty result

- **WHEN** the user has no incorrect answers
- **THEN** the system responds with `200` and an empty list of materials

#### Scenario: Other users' attempts are excluded

- **WHEN** another user has incorrect answers
- **THEN** they do not appear in the response

#### Scenario: Listing needs no model

- **WHEN** the language model is unreachable or not configured
- **THEN** listing mistakes still succeeds
