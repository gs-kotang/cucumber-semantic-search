Feature: Checkout Process
  As a customer
  I want to complete my purchase
  So that I can receive the books I ordered

  Scenario: User can complete checkout with items in cart
    Given the user has items in their shopping cart
    And they are logged in to their account
    When they click the checkout button
    And they enter their shipping address
    And they select a shipping method
    And they review their order summary
    And they click the "Place Order" button
    Then the order should be created successfully
    And they should receive an order confirmation
    And they should be redirected to the order confirmation page

