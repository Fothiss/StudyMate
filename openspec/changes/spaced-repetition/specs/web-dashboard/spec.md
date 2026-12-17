# Spec Delta

## ADDED Requirements

### Requirement: Review Attempts In Recent Results

The client SHALL identify recent attempts that are scheduled review sessions in the dashboard results section.

#### Scenario: Review attempt is identified

- **WHEN** a recent attempt shown on the dashboard is a review session
- **THEN** the results section marks it as a review

#### Scenario: Review session is listed among recent attempts

- **WHEN** the user has completed a review session more recently than another attempt
- **THEN** that session is listed among the recent results and is not confused with a practice test
