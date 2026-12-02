# material-quiz Specification

## Purpose

Lets a user obtain a short summary and multiple-choice questions generated from the text of their own uploaded material, so they can test their knowledge without writing questions by hand.

## Requirements

### Requirement: Quiz Generation

The system SHALL generate a quiz for a material owned by the current user from its extracted text using the configured language model, take the requested numbers of multiple-choice and open questions, store the quiz, and SHALL respond with its identifier and questions without revealing correct options or reference answers.

#### Scenario: Successful generation

- **WHEN** an authenticated user requests a quiz for a material they own that has extracted text
- **THEN** the system responds with `200` and a body containing a non-empty summary, a non-empty list of questions and a test identifier

#### Scenario: Correct answers are withheld

- **WHEN** a generated quiz is returned to the client before the test is submitted
- **THEN** the response carries no correct option, no index of the correct option and no reference answer for any question

#### Scenario: Generated quiz is stored

- **WHEN** a quiz is generated successfully
- **THEN** the system stores the quiz with its questions, answer options and reference answers, and the stored quiz belongs to the requesting user

#### Scenario: Requested counts are used

- **WHEN** the request asks for a given number of multiple-choice questions and a given number of open questions
- **THEN** the system instructs the language model to produce exactly that composition and the returned quiz contains only those two kinds of questions

#### Scenario: Nothing requested

- **WHEN** the request asks for zero multiple-choice questions and zero open questions
- **THEN** the system responds with `422` and no quiz is generated or stored

#### Scenario: Another user's material

- **WHEN** the requested material belongs to a different user
- **THEN** the system responds with `404`

#### Scenario: Unknown material

- **WHEN** the requested material identifier does not exist
- **THEN** the system responds with `404`

#### Scenario: Material without text

- **WHEN** the requested material has no extracted text
- **THEN** the system responds with `422`

#### Scenario: Language model unavailable

- **WHEN** the language model cannot be reached or returns an error
- **THEN** the system responds with `502`, returns no quiz and stores no partial test

#### Scenario: Repeated requests store separate tests

- **WHEN** the same material is requested twice in a row
- **THEN** the system generates and stores two separate tests and returns a different test identifier each time

### Requirement: Generated Quiz Structure

The system MUST validate the language model response before storing it: the quiz has at least one question, every multiple-choice question offers at least two options with a correct answer index pointing at an existing option, and every open question carries a non-empty reference answer, and the validated answer data SHALL be stored with the quiz and SHALL NOT be returned to the client.

#### Scenario: Valid quiz returned

- **WHEN** the language model returns a summary and questions whose kinds and answer data are well formed
- **THEN** the system responds with `200`, stores the correct option index of every multiple-choice question and the reference answer of every open question, and returns every question with its kind and the options needed to answer it

#### Scenario: Malformed quiz rejected

- **WHEN** the language model returns no questions, a multiple-choice question with fewer than two options, an out-of-range answer index, or an open question without a reference answer
- **THEN** the system responds with `502` and does not return the malformed quiz

### Requirement: Stored Test Retrieval

The system SHALL return a stored test owned by the current user with its summary and questions, without revealing correct options or reference answers, and SHALL respond `404` for an unknown test or another user's test.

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

The system SHALL create a new, independent test from a non-empty subset of a stored test's questions, preserving their order and answer data, and SHALL reject an empty, duplicated or unknown selection with `422` without creating a test.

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
