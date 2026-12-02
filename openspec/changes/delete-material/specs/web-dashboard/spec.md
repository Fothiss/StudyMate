# Spec Delta

## ADDED Requirements

### Requirement: Material Deletion Control

The client SHALL let the user delete a material from the dashboard only after an explicit
confirmation that names the loss of its tests and attempts, and SHALL remove the material
from the list on success.

#### Scenario: Control is offered

- **WHEN** the dashboard lists the user's materials
- **THEN** every material row offers a delete control

#### Scenario: Confirmation is required

- **WHEN** the user activates the delete control once
- **THEN** no request is sent and the row asks for confirmation, naming the loss of the material's tests and attempts

#### Scenario: Deletion is confirmed

- **WHEN** the user confirms the deletion
- **THEN** the client sends the delete request and, on success, removes the material from the list and decreases the count

#### Scenario: Deletion is cancelled

- **WHEN** the user cancels the confirmation
- **THEN** the row returns to its normal state, the material stays in the list and no request is sent

#### Scenario: Deletion fails

- **WHEN** the delete request fails with a server error
- **THEN** the block shows a readable message and the material stays in the list

#### Scenario: Practice draft is cleared

- **WHEN** the deleted material is the one the stored practice draft belongs to
- **THEN** the draft is discarded so the practice page does not offer a test that no longer exists

#### Scenario: Deletion needs a session

- **WHEN** the delete request answers `401`
- **THEN** the session is cleared and the browser moves to the sign-in form
