# web-dashboard Specification

## Purpose

Gives a signed-in user one screen that shows what they have already uploaded, lets them add more, and names the parts of the product that do not exist yet instead of offering controls that cannot work.

## Requirements

### Requirement: Materials Summary

The client SHALL show on the dashboard how many materials the user owns and which of them were uploaded most recently.

#### Scenario: User has materials

- **WHEN** the dashboard renders for a user who owns materials
- **THEN** the materials block shows the total count and the most recent items with their title and upload date

#### Scenario: Newest first

- **WHEN** the user owns several materials
- **THEN** they are listed newest first

#### Scenario: List updates after upload

- **WHEN** a material is uploaded from the dashboard
- **THEN** the new material appears in the list and the count increases without a page reload

### Requirement: Empty Materials State

The client SHALL show an explanatory empty state instead of a blank list when the user has no materials.

#### Scenario: No materials

- **WHEN** the user owns no materials
- **THEN** the materials block shows a zero count, an explanation that materials can be added, and the upload control

#### Scenario: Loading is not empty

- **WHEN** the materials request has not finished yet
- **THEN** the empty state is not shown

### Requirement: Material Upload From Dashboard

The client SHALL let an authenticated user upload a `.pdf` file together with a title directly from the dashboard.

#### Scenario: Successful upload

- **WHEN** the user submits a supported file and a non-empty title
- **THEN** the material is accepted and appears in the materials block

#### Scenario: Unsupported file type

- **WHEN** the API answers `415`
- **THEN** the block shows a readable message naming the accepted format and the list is unchanged

#### Scenario: File too large

- **WHEN** the API answers `413`
- **THEN** the block shows a readable message naming the size limit and the list is unchanged

#### Scenario: Material rejected by the API

- **WHEN** the API answers `422` because the PDF has no text layer or exceeds the token limit
- **THEN** the block shows a readable message and the list is unchanged

#### Scenario: Empty title

- **WHEN** the title is empty
- **THEN** the client reports it next to the field and sends no request

#### Scenario: Original filename is shown

- **WHEN** a material is listed
- **THEN** the original filename the user uploaded is displayed with it

### Requirement: Results Section Explained

The client SHALL present the results section as an entry point to the attempt history, showing the most recent completed attempts, and SHALL offer a control that opens the history.

#### Scenario: Results section

- **WHEN** the dashboard renders
- **THEN** the results section names the attempts the user has completed and offers a control that opens the history

#### Scenario: Recent results are shown

- **WHEN** the dashboard renders for a user who has completed attempts
- **THEN** the results section lists the most recent attempts with the material they belong to and their multiple-choice score

#### Scenario: No attempts yet

- **WHEN** the user has not completed any attempt
- **THEN** the results section explains that results appear after a first completed test and still offers the control that opens the history

#### Scenario: Loading is not empty

- **WHEN** the attempts request has not finished yet
- **THEN** the empty state is not shown and a loading indication is presented instead

#### Scenario: Control opens history

- **WHEN** the user activates the control of the results section
- **THEN** the browser opens the results page

#### Scenario: Attempts request fails

- **WHEN** loading the attempts fails with a server error
- **THEN** the section shows a readable message and offers a control that retries the request without hiding the rest of the dashboard

### Requirement: User Identity In Header

The client SHALL show the login of the signed-in user and a sign-out control in the application shell of every authenticated page.

#### Scenario: Login is shown

- **WHEN** the dashboard renders for a signed-in user
- **THEN** the shell shows the `username` returned by `/users/me`

#### Scenario: Profile cannot be read

- **WHEN** `/users/me` answers `401`
- **THEN** the session is cleared and the browser moves to `/login`

### Requirement: Loading And Failure States

The client SHALL distinguish a pending request from a failed one and SHALL let the user recover from a failure.

#### Scenario: Requests pending

- **WHEN** the dashboard is waiting for the profile or the material list
- **THEN** a loading indication is shown instead of content

#### Scenario: Request fails

- **WHEN** loading the profile or the material list fails with a server error
- **THEN** the dashboard shows a readable message and a control that retries the request

### Requirement: Practice Entry Point

The dashboard SHALL offer a primary control that opens the practice page, and SHALL show it whether or not the user owns materials.

#### Scenario: Control is present

- **WHEN** the dashboard renders
- **THEN** a control leading to the practice page is visible

#### Scenario: No materials yet

- **WHEN** the user owns no materials
- **THEN** the control is still present and the practice page itself explains that a material must be uploaded first

### Requirement: Application Navigation

The client SHALL present one persistent navigation shell on every authenticated page, naming at least the dashboard, the practice page and the results page, and SHALL mark the entry of the page currently shown.

#### Scenario: Entries are visible

- **WHEN** any authenticated page renders
- **THEN** the dashboard, practice and results entries are all shown

#### Scenario: Current page is marked

- **WHEN** the user is on the practice page
- **THEN** the practice entry is visually marked as the current one

#### Scenario: Current results page is marked

- **WHEN** the user is on the results page
- **THEN** the results entry is visually marked as the current one

#### Scenario: Navigation outlives page changes

- **WHEN** the user moves between authenticated pages
- **THEN** the shell is neither removed nor rebuilt and keeps its state

### Requirement: Theme Selection

The client SHALL let the user switch between a dark and a light theme, SHALL keep the chosen theme across reloads, and SHALL fall back to the operating system preference when the user has not chosen one.

#### Scenario: Switching themes

- **WHEN** the user activates the theme control
- **THEN** the colours change immediately without a page reload

#### Scenario: Choice is kept

- **WHEN** a user who chose a theme reloads any page
- **THEN** the chosen theme is applied

#### Scenario: No choice made

- **WHEN** the user has never chosen a theme
- **THEN** the theme follows the operating system preference

### Requirement: Material Deletion Control

The client SHALL let the user delete a material from the dashboard only after an explicit confirmation that names the loss of its tests and attempts, and SHALL remove the material from the list on success.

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

### Requirement: Review Attempts In Recent Results

The client SHALL identify recent attempts that are scheduled review sessions in the dashboard results section.

#### Scenario: Review attempt is identified

- **WHEN** a recent attempt shown on the dashboard is a review session
- **THEN** the results section marks it as a review

#### Scenario: Review session is listed among recent attempts

- **WHEN** the user has completed a review session more recently than another attempt
- **THEN** that session is listed among the recent results and is not confused with a practice test
