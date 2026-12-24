# web-progress Specification

## Purpose

Lets a user open the history of completed tests, inspect any past attempt in full and see how they are progressing across their materials.

## Requirements

### Requirement: Attempt History List

The client SHALL list the attempts owned by the current user newest first, naming the material, the submission date and the multiple-choice score of each, identifying review sessions, and SHALL let the user open any of them.

#### Scenario: History is shown

- **WHEN** the user opens the results page
- **THEN** their attempts are listed newest first with the material name, the date and the multiple-choice score of each

#### Scenario: Empty history

- **WHEN** the user has not completed any attempt
- **THEN** the page explains that a result appears after the first completed test and offers a control that opens the practice page

#### Scenario: Loading is not empty

- **WHEN** the attempts request has not finished yet
- **THEN** a loading indication is shown instead of the empty state

#### Scenario: Request fails

- **WHEN** loading the attempts fails with a server error
- **THEN** the page shows a readable message and a control that retries the request

#### Scenario: Attempt is opened

- **WHEN** the user selects an attempt from the list
- **THEN** the breakdown of that attempt is displayed

#### Scenario: Results page requires a session

- **WHEN** a visitor without a stored token opens the results page
- **THEN** the browser moves to the sign-in form and no attempts request is sent

#### Scenario: Review attempts are listed

- **WHEN** the user has completed review sessions
- **THEN** those attempts appear in the history

#### Scenario: Review attempts are identified

- **WHEN** a listed attempt is a review session
- **THEN** the list marks it as a review

### Requirement: Attempt Detail

The client SHALL show a chosen attempt with every question, the answer given, the correct option for multiple-choice questions and the stored score on the five-point scale and feedback for open ones, SHALL identify whether the attempt is a review session, and SHALL address the attempt by URL so reopening it keeps the breakdown.

#### Scenario: Detail is shown

- **WHEN** the user opens an attempt
- **THEN** every question of its test is shown together with the answer the user gave and whether it was correct

#### Scenario: Open answers show score and feedback

- **WHEN** the attempt contains evaluated open answers
- **THEN** each of them shows its score from 0 to 5 and its feedback next to the reference answer

#### Scenario: Unevaluated open answers

- **WHEN** the attempt contains open answers that were never evaluated
- **THEN** they are shown as not checked, with a control that starts the evaluation

#### Scenario: Unanswered questions are named

- **WHEN** a question of the attempt was left unanswered
- **THEN** it is shown as unanswered instead of being omitted

#### Scenario: Reopening keeps the breakdown

- **WHEN** the user reloads the page or opens the attempt link in a new tab
- **THEN** the same attempt breakdown is loaded from the server

#### Scenario: Attempt cannot be read

- **WHEN** the API answers `404` for the requested attempt
- **THEN** the page shows a readable message and a control that returns to the history

#### Scenario: Review session is identified

- **WHEN** the opened attempt is a review session
- **THEN** the breakdown marks it as a review

### Requirement: Progress Summary

The client SHALL summarise the user's progress per material: how many attempts were submitted and the multiple-choice score of the latest one, excluding scheduled review sessions.

#### Scenario: Summary per material

- **WHEN** the user has attempts over several materials
- **THEN** each material with attempts shows its attempt count and the score of its latest attempt

#### Scenario: Material without attempts

- **WHEN** a material has no attempts
- **THEN** it is not presented in the summary as if it had been practised

#### Scenario: Test without multiple-choice questions

- **WHEN** an attempt came from a test that had no multiple-choice questions
- **THEN** its summary line reports no multiple-choice score instead of a zero out of zero

#### Scenario: Review sessions are not counted

- **WHEN** the user completes a review session for a material
- **THEN** the material's attempt count and latest score do not change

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
