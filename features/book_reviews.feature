Feature: Book Reviews
  As a customer
  I want to read and write book reviews
  So that I can make informed purchasing decisions

  Scenario: User can submit a review for a purchased book
    Given the user has purchased a book
    And they are logged in to their account
    When they navigate to the book's product page
    And they click on "Write a Review"
    And they enter a rating of 5 stars
    And they enter a review comment "Excellent book, highly recommended!"
    And they click the "Submit Review" button
    Then the review should be saved successfully
    And the review should appear on the book's product page
    And other users should be able to see the review

