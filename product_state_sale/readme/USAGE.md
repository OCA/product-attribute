To create a new state:

1.  Go to *Sales \> Configuration \> Products \> Product States*.
2.  You can set its name and a description.

To prevent products of a state from being sold:

1.  Open the state and untick *Can Be Sold*.
2.  Products in this state no longer appear in the product selection of
    quotations and sales orders, and cannot be set on order lines.
    Existing order lines are not modified.

![Product state form with the Can Be Sold toggle](../static/description/product_state_form.png)

The flag is enabled by default, so existing states keep their behaviour
until you change them. The list view shows the flag for all states:

![Product state list with the Can Be Sold column](../static/description/product_state_list.png)

Keep *Can Be Sold* ticked on the state marked as *Default state*.
New products get the default state, including the products Odoo
creates by itself, such as the global discount product or the
products of loyalty rewards. If the default state does not allow
sales, Odoo cannot add these products to orders.

Editing states requires the *Product State Manager* group.
