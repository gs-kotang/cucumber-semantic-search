Feature: Wishlist
  As a customer
  I want to save books to my wishlist
  So that I can purchase them later

  Scenario: User can add a book to their wishlist
    Given the user is logged in to their account
    And they are viewing a book product page
    When they click the "Add to Wishlist" button
    Then the book should be added to their wishlist
    And they should see a confirmation message
    And they can view their wishlist to see the saved book
    And they can remove the book from wishlist later

