# quiz-attempts Specification

## Purpose

Lets a user submit answers to a stored quiz, keeps every attempt with its answers and scores, and returns the attempt history so progress over a material can be read back later.

## Requirements

### Requirement: Attempt Creation

The system SHALL create an attempt for a stored test that belongs to the current user, and SHALL persist exactly one answer per question of that test whether or not the user answered it.

#### Scenario: Attempt is created

- **WHEN** an authenticated user submits answers for a test they own
- **THEN** the system responds with `201` and an identifier of the created attempt, and stores one answer row for every question of the test

#### Scenario: Unanswered questions are stored

- **WHEN** the submission omits an answer for some questions of the test
- **THEN** the attempt is still created and each omitted question is stored as unanswered rather than rejected

#### Scenario: Another user's test

- **WHEN** the submitted test belongs to a different user
- **THEN** the system responds with `404` and stores no attempt

#### Scenario: Unknown test

- **WHEN** the submitted test identifier does not exist
- **THEN** the system responds with `404` and stores no attempt

#### Scenario: Repeated submissions create separate attempts

- **WHEN** the same test is submitted twice
- **THEN** the system stores two independent attempts and neither replaces the other

### Requirement: Multiple-Choice Grading

The system SHALL grade every multiple-choice question of an attempt against the correct option stored with that question, without calling the language model, and SHALL count a question without an answer as incorrect.

#### Scenario: Correct and incorrect answers

- **WHEN** an attempt contains multiple-choice answers, some matching the stored correct option and some not
- **THEN** each answer is recorded as correct or incorrect according to the stored option and the attempt reports how many were correct out of how many multiple-choice questions it holds

#### Scenario: Unanswered question counts as incorrect

- **WHEN** a multiple-choice question is left unanswered at submission
- **THEN** it is recorded as incorrect and included in the total

#### Scenario: Grading needs no model

- **WHEN** the language model is unreachable or not configured
- **THEN** creating an attempt and grading its multiple-choice questions still succeeds

#### Scenario: Test without multiple-choice questions

- **WHEN** the submitted test contains only open questions
- **THEN** the attempt is created with a multiple-choice total of zero and no grade is invented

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

### Requirement: Attempt History

The system SHALL list the attempts owned by the current user newest first and SHALL return a single attempt together with its questions, the answers given, the correct options and any stored feedback.

#### Scenario: History is listed

- **WHEN** the user owns several attempts
- **THEN** the response contains only that user's attempts, newest first, each naming its test, material and multiple-choice score

#### Scenario: Empty history

- **WHEN** the current user has no attempts
- **THEN** the system responds with `200` and an empty array

#### Scenario: Attempt detail

- **WHEN** the user requests an attempt they own
- **THEN** the response shows every question of its test with the answer given, the correct option for multiple-choice questions and the stored score and feedback for open ones

#### Scenario: Another user's attempt

- **WHEN** the requested attempt belongs to a different user
- **THEN** the system responds with `404` without revealing that the attempt exists

#### Scenario: Unknown attempt

- **WHEN** the requested attempt identifier does not exist
- **THEN** the system responds with `404`

### Requirement: Mistake Listing

The system SHALL return, grouped by material and without calling the language model, every
canonical question whose most recent answer by the current user, across all copies of that
question, was incorrect, reporting the answer given, the correct option or reference answer,
and the number of attempts that failed any copy of it.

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
