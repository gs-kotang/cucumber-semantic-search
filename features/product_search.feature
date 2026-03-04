Feature: Product Search
  As a customer
  I want to search for books
  So that I can find the books I'm looking for

  Scenario: User can search for books by title
    Given the user is on the bookstore homepage
    When they enter "The Great Gatsby" in the search bar
    And they click the search button
    Then they should see search results containing "The Great Gatsby"
    And the results should display book title, author, and price
    And they should be able to click on a book to view details

