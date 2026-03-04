Feature: Inventory Management
  As a store administrator
  I want to manage book inventory
  So that I can track stock levels and availability

  Scenario: Administrator can update book stock quantity
    Given the administrator is logged in to the admin panel
    And they navigate to the inventory management page
    When they select a book from the inventory list
    And they update the stock quantity to 100
    And they click the "Save Changes" button
    Then the inventory should be updated successfully
    And the book's availability status should reflect the new stock level
    And customers should see the updated stock information

