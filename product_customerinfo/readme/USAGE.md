There's a new section on *Sales* tab of the product form called
"Customers", where you can define records for customers with the same
structure of the suppliers.

There's a new option on pricelist items that allows to get the prices
from the supplierinfo at the product form.

With a customer in the context, the product name starts with the
customer product code instead of the internal reference. Set the
`display_customer_code` context key to False to keep the internal
reference.
