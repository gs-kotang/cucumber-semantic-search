Feature: Payment Processing
  As a customer
  I want to pay for my order securely
  So that my payment information is protected

  Scenario: User can pay for order using credit card
    Given the user is on the payment page during checkout
    When they enter their credit card number "4111111111111111"
    And they enter the card expiry date "12/25"
    And they enter the CVV "123"
    And they enter the cardholder name "John Doe"
    And they click the "Pay Now" button
    Then the payment should be processed successfully
    And they should receive a payment confirmation
    And the order status should be updated to "Paid"

