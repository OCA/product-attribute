{
    "name": "Product TradeIn",
    "summary": "Add Product TradeIn features to product management",
    "description": """
This module introduces a feature to mark products as available for trade-in.
By setting the 'Is_Tradein' boolean value in the 'product.template' model,
users can specify which products are eligible for trade-in.
When booking a repair for trade-in, 
only products marked as 'Is_Tradein' will be displayed.
    """,
    "version": "18.0.1.0.0",
    "category": "Product",
    "author": "Coder4web, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/product-attribute",
    "license": "LGPL-3",
    "development_status": "Alpha",
    "installable": True,
    "depends": [
        "product",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/product_template_views.xml",
    ],
}
