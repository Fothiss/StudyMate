# Spec Delta

## ADDED Requirements

### Requirement: Mistakes Review

The client SHALL present the questions the user answered incorrectly, grouped by material,
showing the answer given, the correct option or reference answer and the number of failed
attempts, and SHALL state explicitly when there are no mistakes.

#### Scenario: Section is shown

- **WHEN** the results page renders and the user has mistakes
- **THEN** a section named for review lists the mistakes grouped by material

#### Scenario: Multiple-choice mistake details

- **WHEN** a listed mistake is a multiple-choice question
- **THEN** it shows the option the user chose and the correct option

#### Scenario: Open-answer mistake details

- **WHEN** a listed mistake is an open question
- **THEN** it shows the answer the user gave and the reference answer

#### Scenario: Unanswered mistake is named

- **WHEN** a listed mistake was left unanswered
- **THEN** it is shown as unanswered instead of an empty answer

#### Scenario: No mistakes

- **WHEN** the user has no incorrect answers
- **THEN** the section explains that there is nothing to review and does not show an empty list

#### Scenario: Loading is not empty

- **WHEN** the mistakes request has not finished yet
- **THEN** a loading indication is shown instead of the empty state

#### Scenario: Request fails

- **WHEN** loading mistakes fails with a server error
- **THEN** the section shows a readable message and a control that retries the request

#### Scenario: Source attempt is reachable

- **WHEN** the user opens a listed mistake
- **THEN** the breakdown of the attempt where the question was last answered opens

#### Scenario: Fixed mistake leaves the section

- **WHEN** the user answers a listed question correctly in a later attempt and the page is reloaded
- **THEN** the question no longer appears in the section
