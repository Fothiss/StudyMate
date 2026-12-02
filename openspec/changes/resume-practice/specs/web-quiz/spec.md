# Spec Delta

## ADDED Requirements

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
