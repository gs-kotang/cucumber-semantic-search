Feature: Order Tracking
  As a customer
  I want to track my order status
  So that I know when my books will arrive

  Scenario: User can view order tracking information
    Given the user has placed an order
    And they are logged in to their account
    When they navigate to the "My Orders" page
    And they click on a specific order
    Then they should see the order status "Processing"
    And they should see the order number
    And they should see the estimated delivery date
    And they should see the shipping address
    And they should see a tracking number if the order is shipped

