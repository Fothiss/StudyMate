# learning-materials Specification

## Purpose

Lets a user upload study materials and retrieve exactly their own materials, so later generation features always have a well-defined, owned source document to work from.

## Requirements

### Requirement: Material Upload

The system SHALL accept a PDF study material together with a non-empty title, persist the file in internal storage and create a record owned by the authenticated user.

#### Scenario: Successful upload

- **WHEN** an authenticated user posts a `.pdf` file with a non-empty title
- **THEN** the system responds with `201` and a body containing `id`, `title`, `filename` and `created_at`

#### Scenario: Unsupported file type

- **WHEN** the uploaded file has an extension other than `.pdf`, including `.docx` and `.pptx`
- **THEN** the system responds with `415` and neither a file nor a record is stored

#### Scenario: File larger than the limit

- **WHEN** the uploaded file exceeds the configured size limit
- **THEN** the system responds with `413` and neither a file nor a record is stored

#### Scenario: Empty title

- **WHEN** the title is missing or empty
- **THEN** the system responds with `422` and neither a file nor a record is stored

### Requirement: Material Text Extraction

The system SHALL extract the PDF text layer during upload and keep it with the material record, and SHALL reject the upload when the extracted text is empty or exceeds the configured token limit.

#### Scenario: Text layer extracted

- **WHEN** an authenticated user uploads a PDF that has a text layer
- **THEN** the system responds with `201` and the stored material keeps its extracted text

#### Scenario: No text layer

- **WHEN** the uploaded PDF has no text layer, for example a scan
- **THEN** the system responds with `422` and neither a file nor a record is stored

#### Scenario: Text above the token limit

- **WHEN** the extracted text exceeds the configured limit of 30 000 tokens
- **THEN** the system responds with `422` and neither a file nor a record is stored

### Requirement: Material Listing

The system SHALL return only the materials owned by the current user, ordered newest first.

#### Scenario: Only own materials are listed

- **WHEN** two different users both have materials and one of them lists materials
- **THEN** the response contains only the materials of the requesting user

#### Scenario: Empty listing

- **WHEN** the current user has no materials
- **THEN** the system responds with `200` and an empty array

### Requirement: Material Card

The system SHALL return a single material only when it belongs to the current user and SHALL respond `404` otherwise, without revealing that another user's material exists.

#### Scenario: Own material

- **WHEN** the current user requests a material identifier they own
- **THEN** the system responds with `200` and that material

#### Scenario: Another user's material

- **WHEN** the requested material belongs to a different user
- **THEN** the system responds with `404`

#### Scenario: Unknown material

- **WHEN** the requested identifier does not exist
- **THEN** the system responds with `404`

### Requirement: Storage Isolation

The system SHALL store each material file under a directory unique to that material and MUST NOT let client-supplied names place a file outside that directory.

#### Scenario: Duplicate filenames do not collide

- **WHEN** two materials are uploaded with the same original filename
- **THEN** both files are stored and neither overwrites the other

#### Scenario: Path traversal attempt

- **WHEN** the uploaded filename contains `..` or path separators
- **THEN** the file is written inside that material's own directory and no file is written elsewhere

#### Scenario: Original filename preserved

- **WHEN** any material is stored
- **THEN** its card still reports the original filename the user uploaded

### Requirement: Material Deletion

The system SHALL delete a material owned by the current user together with its stored file, its tests and their questions, its attempts with their answers, and its review cards with their review events, and SHALL respond `404` for an unknown material or another user's material.

#### Scenario: Own material is deleted

- **WHEN** an authenticated user deletes a material they own
- **THEN** the system responds with `204` and the material is absent from the user's material list and card

#### Scenario: Related data is deleted

- **WHEN** a material that has tests, attempts and review cards is deleted
- **THEN** its tests, questions, options, reference answers, attempts, answers, review cards and review events no longer exist

#### Scenario: File is removed

- **WHEN** a material is deleted
- **THEN** the stored file of that material is removed from storage

#### Scenario: Another user's material

- **WHEN** the material belongs to a different user
- **THEN** the system responds with `404` and neither the material nor its data is deleted

#### Scenario: Unknown material

- **WHEN** the material identifier does not exist
- **THEN** the system responds with `404`

#### Scenario: Repeated deletion

- **WHEN** the same material is deleted twice
- **THEN** the second request responds with `404`

#### Scenario: Deletion needs no model

- **WHEN** the language model is unreachable or not configured
- **THEN** deleting the material still succeeds

### Requirement: Material Text Preview

The system SHALL return the text extracted from a material owned by the current user together
with an estimate of its size in tokens, and SHALL respond `404` for an unknown material or
another user's material.

#### Scenario: Own text is returned

- **WHEN** an authenticated user requests the text of a material they own
- **THEN** the system responds with `200` and the text that generation uses for that material

#### Scenario: Size is reported

- **WHEN** the text of a material is returned
- **THEN** the response includes a token estimate for that text

#### Scenario: Another user's material

- **WHEN** the requested material belongs to a different user
- **THEN** the system responds with `404`

#### Scenario: Unknown material

- **WHEN** the requested material identifier does not exist
- **THEN** the system responds with `404`

#### Scenario: Reading needs no model

- **WHEN** the language model is unreachable or not configured
- **THEN** reading the material text still succeeds
