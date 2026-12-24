# web-quiz Specification

## Purpose

Lets a signed-in user configure a practice test over one of their own materials, answer it without seeing the correct answers beforehand, and receive a scored result with a breakdown of every question.

## Requirements

### Requirement: Practice Configuration

The client SHALL let the user pick one of their materials and request how many multiple-choice and how many open questions the test should contain, and SHALL NOT send a generation request when both counts are zero.

#### Scenario: Materials offered

- **WHEN** the user owns at least one material
- **THEN** every material can be chosen as the test source and the most recent one is preselected

#### Scenario: Default counts

- **WHEN** the practice page opens
- **THEN** the form requests five multiple-choice questions and zero open questions

#### Scenario: Both counts zero

- **WHEN** the requested multiple-choice count and open count are both zero
- **THEN** the form reports the problem next to the fields and sends no request

#### Scenario: Counts out of range

- **WHEN** a requested count is negative or above the documented maximum
- **THEN** the form rejects the value without sending a request

### Requirement: Quiz Generation From Practice Page

The client SHALL request generation with the chosen counts, SHALL keep the returned test identifier for the later submission, and SHALL show a waiting indication for the whole request, which may take up to a minute.

#### Scenario: Generation pending

- **WHEN** a generation request is in flight
- **THEN** the trigger is disabled and a waiting indication is shown instead of questions

#### Scenario: Generation succeeds

- **WHEN** the API answers `200`
- **THEN** the generated test replaces the configuration form and the first question is shown

#### Scenario: Test identifier is kept

- **WHEN** generation succeeds and the user starts answering
- **THEN** the client keeps the returned test identifier and submits the answers against it

#### Scenario: Generation fails

- **WHEN** the API answers `502` or the request fails
- **THEN** the page shows a readable message, offers a retry control, and shows no partial test

#### Scenario: Material cannot produce a test

- **WHEN** the API answers `422` for the chosen material
- **THEN** the page shows a readable message and no partial test

#### Scenario: Fewer questions than requested

- **WHEN** the API returns fewer questions than were requested
- **THEN** the returned questions are used and the shortfall is stated

### Requirement: Answers Hidden During Practice

The client MUST NOT reveal correct options, open-answer references, scores or feedback while the test is in progress, and the payload it receives during practice MUST NOT carry them.

#### Scenario: Multiple-choice question shown

- **WHEN** a multiple-choice question is displayed before submission
- **THEN** no option is marked, highlighted or otherwise identifiable as correct

#### Scenario: Open question shown

- **WHEN** an open question is displayed before submission
- **THEN** no reference answer and no feedback is shown

#### Scenario: Practice payload carries no answers

- **WHEN** the client receives the generated test before submission
- **THEN** the payload contains no correct option, no index of it and no reference answer that could be inspected

#### Scenario: Result reveals answers

- **WHEN** the user submits the test
- **THEN** the correct option of every multiple-choice question becomes identifiable

### Requirement: Sequential Practice Progress

The client SHALL present one question at a time together with the position in the test, and SHALL let the user revisit answered questions without losing the chosen answers.

#### Scenario: Position is shown

- **WHEN** a question is displayed
- **THEN** its position and the total number of questions are shown

#### Scenario: Moving backwards

- **WHEN** the user returns to a previously answered question
- **THEN** the answer already given for it is still there

#### Scenario: Submitting with unanswered questions

- **WHEN** the user submits while some questions are unanswered
- **THEN** the submission is accepted and each unanswered multiple-choice question counts as incorrect

### Requirement: Practice Result

After submission the client SHALL show the number of correctly answered multiple-choice questions and a per-question breakdown taken from the stored attempt, naming the answer the user gave and the correct one.

#### Scenario: Choice score

- **WHEN** a test with multiple-choice questions is submitted
- **THEN** the result shows the number of correct answers and the total number of multiple-choice questions as reported by the API

#### Scenario: Breakdown

- **WHEN** the result is displayed
- **THEN** every question shows the answer the user gave, and every multiple-choice question also shows the correct option

#### Scenario: Result is read from the server

- **WHEN** the result is displayed, now or after a reload
- **THEN** its content comes from the stored attempt rather than from a comparison performed in the browser

#### Scenario: Only open questions

- **WHEN** the submitted test contains no multiple-choice questions
- **THEN** no multiple-choice score is presented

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

### Requirement: Practice State Survives Reload

The client SHALL keep the draft of an unfinished attempt — the test identifier, the answers given and the current question — in the browser session storage, and SHALL restore the result of a submitted attempt from the server when the page is reopened.

#### Scenario: Reload restores the test

- **WHEN** the page is reloaded while a test is in progress
- **THEN** the same test, the answers already given and the current question are shown again without a new generation request

#### Scenario: Reload restores a submitted result

- **WHEN** the page is reloaded while a result is displayed
- **THEN** the result is read again from the stored attempt and shown as before

#### Scenario: Result outlives the tab

- **WHEN** the browser tab is closed and the results page is opened later
- **THEN** the submitted attempt is still available in the history

#### Scenario: New generation replaces stored state

- **WHEN** the user generates a new test
- **THEN** the stored draft of the previous one is discarded

#### Scenario: New tab starts fresh

- **WHEN** the practice page is opened in a new tab
- **THEN** no unfinished draft is restored

### Requirement: Practice From A Stored Test

The client SHALL let the user start practice from a stored test — all of its questions or only the questions answered incorrectly — without requesting generation, and SHALL keep the started test as the ordinary practice draft.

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

### Requirement: Unfinished Practice Is Surfaced

The client SHALL show on the dashboard that an unfinished practice exists, naming its
material and current position, and SHALL let the user continue it or discard it after an
explicit confirmation.

#### Scenario: Unfinished practice is offered

- **WHEN** the dashboard renders in a tab that holds an unfinished practice draft
- **THEN** a card names the material and the current position in the test

#### Scenario: Position is reported

- **WHEN** the draft is on the third of seven questions
- **THEN** the card reports the third question out of seven

#### Scenario: Practice is continued

- **WHEN** the user activates the continue control
- **THEN** the practice page opens with the same test, the answers already given and the same current question

#### Scenario: Discard requires confirmation

- **WHEN** the user activates the discard control once
- **THEN** the draft is kept and the card asks for confirmation

#### Scenario: Discard is cancelled

- **WHEN** the user cancels the discard confirmation
- **THEN** the card returns to its normal state and the draft is still available

#### Scenario: Discard is confirmed

- **WHEN** the user confirms the discard
- **THEN** the draft is removed and the card disappears without a page reload

#### Scenario: No draft, no card

- **WHEN** the tab holds no practice draft
- **THEN** the dashboard shows no unfinished-practice card

#### Scenario: Submitted practice is not offered

- **WHEN** the user has just submitted the test and opens the dashboard
- **THEN** no unfinished-practice card is shown

#### Scenario: New tab starts fresh

- **WHEN** the dashboard is opened in a new tab
- **THEN** no unfinished-practice card is shown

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
