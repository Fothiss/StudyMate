# spaced-repetition Specification

## Purpose

Turns questions the user has answered incorrectly into review cards with a due date, and
builds practice sessions from the cards that are due.

## Requirements

### Requirement: Review Quality

The system SHALL convert each graded answer into an SM-2 quality from 0 to 5: an open
answer uses its stored score, a correct multiple-choice answer maps to 4, an incorrect one
to 2, and an unanswered one to 0. A quality below 3 means the review failed.

#### Scenario: Open answer uses its score

- **WHEN** an open answer is evaluated on the 0–5 scale
- **THEN** its quality equals its stored score

#### Scenario: Correct multiple-choice answer

- **WHEN** a multiple-choice question is answered correctly
- **THEN** its quality is 4

#### Scenario: Incorrect multiple-choice answer

- **WHEN** a multiple-choice question is answered incorrectly
- **THEN** its quality is 2

#### Scenario: Unanswered multiple-choice question

- **WHEN** a multiple-choice question is submitted without an answer
- **THEN** its quality is 0

#### Scenario: Unevaluated open answer has no quality

- **WHEN** an open answer has never been evaluated
- **THEN** it produces no review quality and no review event

#### Scenario: Review failure

- **WHEN** a graded answer has quality below 3
- **THEN** the review counts as failed

### Requirement: Review Card Creation

The system SHALL keep at most one review card per user and canonical question. It SHALL
create a card when an answer graded below 3 is recorded for a canonical question without
one, SHALL NOT create a card for a first correct answer, and SHALL treat every copy of a
canonical question as the same card.

#### Scenario: First failed multiple-choice answer creates a card

- **WHEN** a user answers a multiple-choice question incorrectly and has no card for its canonical question
- **THEN** the system creates one card for that user and canonical question

#### Scenario: First correct answer creates no card

- **WHEN** a user answers a question correctly without ever having failed it
- **THEN** no card is created

#### Scenario: Failed open answer creates a card

- **WHEN** an open answer receives a score below 3 and its canonical question has no card
- **THEN** the system creates one card

#### Scenario: Copies share one card

- **WHEN** the same canonical question is answered through a retaken or review copy
- **THEN** the answer uses the existing card rather than creating a second one

#### Scenario: Correct answer after failure keeps the card

- **WHEN** a user who has a card answers its canonical question correctly
- **THEN** the card remains and its schedule is updated

### Requirement: Review Schedule

The system SHALL schedule each card from its review events using SM-2 with an initial
ease of 2.5 and a minimum ease of 1.3. A failed review SHALL reset repetitions and make
the card due one day later; successful intervals SHALL be 1 and 6 days, then the previous
interval multiplied by ease and rounded. Due date and ease SHALL be persisted.

#### Scenario: Failure schedules the next day

- **WHEN** a card receives a failed review on a given day
- **THEN** its due date is one day after that review

#### Scenario: Successful intervals grow

- **WHEN** a card receives two successful reviews in a row
- **THEN** the first makes it due after one day and the second after six days

#### Scenario: Later success multiplies the interval

- **WHEN** a card with an established interval receives a successful review
- **THEN** the next interval is the previous interval multiplied by ease and rounded

#### Scenario: Failure resets the interval

- **WHEN** a card with a long interval receives a failed review
- **THEN** its repetition count is reset and the card is due one day later

#### Scenario: Ease has a floor

- **WHEN** repeated failures would lower ease below 1.3
- **THEN** ease is stored as 1.3

### Requirement: Schedule Updates

The system SHALL record at most one review event per answer and update a card exactly once
for each graded answer to its canonical question. An open answer SHALL affect the
schedule only after a successful evaluation; a repeated evaluation SHALL replace that
event's quality and recompute the schedule without counting another review.

#### Scenario: Choice answer updates on submission

- **WHEN** an attempt with multiple-choice answers is submitted
- **THEN** every answer to a carded question updates the card in the same transaction

#### Scenario: Open answer waits for evaluation

- **WHEN** an attempt with an open answer to a carded question is submitted
- **THEN** the schedule does not change until the evaluation succeeds

#### Scenario: Evaluation failure leaves the schedule unchanged

- **WHEN** the language model fails to evaluate open answers
- **THEN** no review event is added and no card's schedule changes

#### Scenario: Repeated evaluation updates one event

- **WHEN** the same open answer is evaluated again and its score changes
- **THEN** the existing event gets the new quality and the schedule is recomputed, with no second event

#### Scenario: Scheduled update from any test

- **WHEN** a carded question is answered in a generated, retaken or review test
- **THEN** the answer updates the same card

### Requirement: Due Reviews

The system SHALL return the current user's review cards due at or before the current time,
grouped by material, each group reporting the material identifier, title and due count.
Other users' cards SHALL be excluded and no language model SHALL be called.

#### Scenario: Due cards are grouped by material

- **WHEN** the user has due cards in two materials
- **THEN** the response has one group per material with its identifier, title and count

#### Scenario: Future cards are omitted

- **WHEN** a card's due date is in the future
- **THEN** it is not included in the response or in the counts

#### Scenario: Other users' cards are excluded

- **WHEN** another user has due cards
- **THEN** they are absent from the response

#### Scenario: Empty due list

- **WHEN** the user has no due cards
- **THEN** the response is an empty list

#### Scenario: Listing needs no model

- **WHEN** the language model is unavailable
- **THEN** the due list is still returned

### Requirement: Review Session

The system SHALL create a review session for a material owned by the current user from all
of that material's due cards, as a new test containing copies of their canonical
questions. The session SHALL withhold answer data, mark its origin as review, call no
model and leave source tests unchanged.

#### Scenario: Session contains only due questions

- **WHEN** the user starts a review for a material that has due cards
- **THEN** the session contains exactly those due questions of that material, most overdue first

#### Scenario: Future and other-material cards are excluded

- **WHEN** the material also has future cards or the user has due cards in another material
- **THEN** the session contains neither of them

#### Scenario: Nothing to review

- **WHEN** the material has no due cards
- **THEN** the system responds with `422` and creates no test

#### Scenario: Another user's material

- **WHEN** the requested material belongs to a different user
- **THEN** the system responds with `404` and creates no test

#### Scenario: Answer data is withheld

- **WHEN** the review session is returned
- **THEN** the response carries no correct option index and no reference answer

#### Scenario: Session origin is review

- **WHEN** a review session is created
- **THEN** its test and attempts are identifiable as review sessions

#### Scenario: Starting a session does not change the schedule

- **WHEN** the review session is created but not yet submitted
- **THEN** the cards remain due and no review event is added

#### Scenario: Source tests are unchanged

- **WHEN** a review session is created
- **THEN** the source tests keep their questions, order and identifiers

#### Scenario: Session needs no model

- **WHEN** the language model is unavailable
- **THEN** the review session is still created

#### Scenario: Session is submitted as an attempt

- **WHEN** the user submits the review session
- **THEN** a normal attempt is stored and the earlier attempts remain unchanged
