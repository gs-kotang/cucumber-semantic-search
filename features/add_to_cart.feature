Feature: Add to Cart
  As a customer
  I want to add books to my shopping cart
  So that I can purchase multiple items together

  Scenario: User can add a book to the shopping cart
    Given the user is viewing a book product page
    When they click the "Add to Cart" button
    Then the book should be added to their shopping cart
    And the cart icon should show the updated item count
    And they should see a confirmation message "Item added to cart"
    And they can view the cart to see the added book

