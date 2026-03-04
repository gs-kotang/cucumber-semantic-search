Feature: User Registration
  As a new customer
  I want to register for an account
  So that I can access the bookstore features

  Scenario: New user can register with valid email and password
    Given the user is on the registration page
    When they enter a valid email address "user@example.com"
    And they enter a password "SecurePass123"
    And they confirm the password "SecurePass123"
    And they click the register button
    Then they should be successfully registered
    And they should receive a confirmation email
    And they should be redirected to the home page

