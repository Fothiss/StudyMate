# Spec Delta

## ADDED Requirements

### Requirement: Material Text Reading

The client SHALL let the user reveal the text extracted from a material on demand, showing
its estimated size, with loading and failure states, and SHALL NOT request that text together
with the material list.

#### Scenario: Control is offered

- **WHEN** the dashboard lists the user's materials
- **THEN** every material row offers a control that reveals its extracted text

#### Scenario: Text is requested on demand

- **WHEN** the material list is loaded
- **THEN** no material text is requested until the user activates the control

#### Scenario: Text is shown

- **WHEN** the user activates the control and the request succeeds
- **THEN** the extracted text and its estimated token count are shown in a scrollable block

#### Scenario: Loading is indicated

- **WHEN** the text request is in flight
- **THEN** the row shows a loading indication instead of the text

#### Scenario: Request fails

- **WHEN** the text request fails with a server error
- **THEN** the row shows a readable message and a control that retries the request

#### Scenario: Reopening does not refetch

- **WHEN** the user hides the text and reveals it again
- **THEN** the already loaded text is shown without a second request
