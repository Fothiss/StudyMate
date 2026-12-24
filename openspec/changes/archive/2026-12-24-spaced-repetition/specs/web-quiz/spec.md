# Spec Delta

## MODIFIED Requirements

### Requirement: Open Answer Evaluation

The client SHALL request evaluation of the stored open answers of the submitted attempt in a single request and SHALL display the returned score on the five-point scale and feedback for each of them, and a failed evaluation MUST NOT discard the multiple-choice result already stored.

#### Scenario: Single evaluation request

- **WHEN** the submitted test contains more than one open answer
- **THEN** all of them are evaluated by one request for that attempt

#### Scenario: Feedback displayed

- **WHEN** the evaluation succeeds
- **THEN** every open question shows its score from 0 to 5 and its feedback

#### Scenario: Evaluation pending

- **WHEN** the evaluation request is in flight
- **THEN** a waiting indication is shown in place of the open-question feedback while the multiple-choice result stays visible

#### Scenario: Evaluation fails

- **WHEN** the evaluation request answers `502` or fails
- **THEN** the page shows a readable message and a control that retries the evaluation, and the multiple-choice result is still shown

## ADDED Requirements

### Requirement: Scheduled Review From Dashboard

The client SHALL show on the dashboard the questions due for review, grouped by material, and SHALL start a review session for one material as the ordinary practice draft without requesting generation; it SHALL NOT replace an unfinished practice draft.

#### Scenario: Due reviews are shown

- **WHEN** the dashboard renders for a user with due review cards
- **THEN** the review block names each material with due cards and its due count

#### Scenario: Nothing due

- **WHEN** the user has no due review cards
- **THEN** the review block is shown with an explanation that there is nothing to review yet

#### Scenario: Loading is not empty

- **WHEN** the due request has not finished yet
- **THEN** a loading indication is shown instead of the empty state

#### Scenario: Request fails

- **WHEN** loading the due reviews fails with a server error
- **THEN** the block shows a readable message and a control that retries the request without hiding the rest of the dashboard

#### Scenario: Review starts

- **WHEN** the user activates the review control for a material with due cards
- **THEN** the practice page opens with exactly those questions and no generation request is sent

#### Scenario: Start is not repeated while pending

- **WHEN** the review session request is in flight
- **THEN** the start control is disabled

#### Scenario: Start fails

- **WHEN** the review session request answers with an error
- **THEN** the block shows a readable message and the dashboard stays available

#### Scenario: Review is submitted as a new attempt

- **WHEN** the user submits a review session
- **THEN** a new attempt is stored and the earlier attempts remain unchanged

#### Scenario: Unfinished draft is not replaced

- **WHEN** the tab holds an unfinished practice draft
- **THEN** the review start controls are not offered and the block explains that the current practice must be finished or discarded first

#### Scenario: Reload keeps the review

- **WHEN** the page is reloaded while a review session is in progress
- **THEN** the same test, the answers already given and the current question are restored without a new request
