# Spec Delta

## MODIFIED Requirements

### Requirement: Open Answer Evaluation

The system SHALL evaluate the open answers stored in an attempt against the material text and the reference answers stored with those questions, and SHALL persist an integer score from 0 to 5, with 3 as the pass mark, and written feedback for each evaluated answer.

#### Scenario: Evaluation succeeds

- **WHEN** an authenticated user asks to check an attempt containing answered open questions
- **THEN** the system responds with `200` and an integer score from 0 to 5 and feedback for every open question of the attempt, and keeps both with the attempt

#### Scenario: Empty answer is not sent to the model

- **WHEN** an open question of the attempt has no answer
- **THEN** the system scores it zero with explanatory feedback and sends nothing about it to the language model

#### Scenario: Language model unavailable

- **WHEN** the language model cannot be reached or returns an error
- **THEN** the system responds with `502` and the attempt keeps the answers already stored, with no partial evaluation written

#### Scenario: Malformed evaluation rejected

- **WHEN** the language model returns a score outside the allowed range or omits an answer
- **THEN** the system responds with `502` and writes no evaluation

#### Scenario: Repeated check overwrites

- **WHEN** the check is requested twice for the same attempt
- **THEN** the answers are evaluated afresh and the stored scores and feedback are replaced by the new ones

#### Scenario: Another user's attempt

- **WHEN** the requested attempt belongs to a different user
- **THEN** the system responds with `404`

### Requirement: Mistake Listing

The system SHALL return, grouped by material and without calling the language model, every canonical question whose most recent answer by the current user, across all copies of that question, was incorrect, reporting the answer given, the correct option or reference answer, and the number of attempts that failed any copy of it.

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

- **WHEN** the latest answer to an open question has a stored score below 3 out of 5
- **THEN** the question is listed with the answer given and the reference answer

#### Scenario: Unevaluated open answer is not a mistake

- **WHEN** an open answer has never been evaluated by the model
- **THEN** its question is not listed until a score is stored

#### Scenario: A fixed mistake disappears

- **WHEN** a later attempt answers a previously failed question correctly
- **THEN** the question is absent from the response even though earlier attempts failed it

#### Scenario: A fixed mistake disappears after a retake

- **WHEN** a user retries a failed question through a derived test and answers it correctly
- **THEN** the canonical question is absent from the response even though the original copy is still wrong

#### Scenario: A later failure on a copy becomes the latest mistake

- **WHEN** an earlier answer to the question was correct and a copy is later answered incorrectly
- **THEN** the canonical question is listed with the latest wrong answer

#### Scenario: Repeated failure is reported once

- **WHEN** the same canonical question was answered incorrectly in several attempts or copies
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

## ADDED Requirements

### Requirement: Attempt Origin

The system SHALL record whether a test was generated as a practice test, derived as a retake, or created as a scheduled review session, and SHALL expose that origin in attempt history and attempt detail.

#### Scenario: Generated test origin

- **WHEN** a test is generated from a material
- **THEN** its attempts report origin `generated`

#### Scenario: Retake origin

- **WHEN** a test is derived from selected questions
- **THEN** its attempts report origin `retake`

#### Scenario: Review origin

- **WHEN** a review session is created
- **THEN** its attempts report origin `review`

#### Scenario: History exposes origin

- **WHEN** the user lists their attempts
- **THEN** every attempt carries its origin

#### Scenario: Detail exposes origin

- **WHEN** the user opens an attempt
- **THEN** the attempt carries its origin

### Requirement: Mistake Markers

The attempt detail SHALL mark every question that counts as a mistake under the same rule as mistake listing: an incorrect or unanswered multiple-choice question, and an evaluated open answer scoring below 3. An unevaluated open answer SHALL NOT be marked.

#### Scenario: Incorrect multiple-choice answer is marked

- **WHEN** the attempt detail contains a wrongly answered multiple-choice question
- **THEN** that question is marked as a mistake

#### Scenario: Correct multiple-choice answer is not marked

- **WHEN** the attempt detail contains a correctly answered multiple-choice question
- **THEN** that question is not marked as a mistake

#### Scenario: Unanswered multiple-choice question is marked

- **WHEN** the attempt detail contains an unanswered multiple-choice question
- **THEN** that question is marked as a mistake

#### Scenario: Low-scored open answer is marked

- **WHEN** the attempt detail contains an open answer scored below 3
- **THEN** that question is marked as a mistake

#### Scenario: Open answer at the pass mark is not marked

- **WHEN** the attempt detail contains an open answer scored 3 or higher
- **THEN** that question is not marked as a mistake

#### Scenario: Unevaluated open answer is not marked

- **WHEN** the attempt detail contains an open answer with no score
- **THEN** that question is not marked as a mistake
