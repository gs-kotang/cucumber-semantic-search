Feature: User Login
  As a registered user
  I want to log in to my account
  So that I can access my personalized bookstore features

  Scenario: Registered user can log in with valid credentials
    Given the user is on the login page
    When they enter their email "user@example.com"
    And they enter their password "SecurePass123"
    And they click the login button
    Then they should be successfully logged in
    And they should see their account dashboard
    And they should see a welcome message with their name

