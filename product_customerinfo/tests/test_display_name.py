# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo.addons.base.tests.common import BaseCommon


class TestDisplayName(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = cls.env["res.partner"].create({"name": "Customer"})
        cls.product = cls.env["product.product"].create(
            {"name": "Variant Product", "default_code": "INT-1"}
        )
        cls.template = cls.env["product.template"].create(
            {"name": "Template Product", "default_code": "INT-2"}
        )
        cls.env["product.customerinfo"].create(
            [
                {
                    "partner_id": cls.customer.id,
                    "product_tmpl_id": cls.product.product_tmpl_id.id,
                    "product_id": cls.product.id,
                    "product_code": "CUST-1",
                },
                {
                    "partner_id": cls.customer.id,
                    "product_tmpl_id": cls.template.id,
                    "product_code": "CUST-2",
                },
            ]
        )

    def test_variant_customer_code(self):
        product = self.product.with_context(partner_id=self.customer.id)
        self.assertEqual(product.display_name, "[CUST-1] Variant Product")

    def test_variant_without_customer_code(self):
        """The context key keeps the internal reference for the customer.

        Scenario:
            1. Give a product variant a customer product code.
            2. Read its name for that customer, with the key set to False.
        Expected:
            - The name starts with the internal reference.
        """
        product = self.product.with_context(
            partner_id=self.customer.id, display_customer_code=False
        )
        self.assertEqual(product.display_name, "[INT-1] Variant Product")

    def test_template_customer_code(self):
        template = self.template.with_context(partner_id=self.customer.id)
        self.assertEqual(template.display_name, "[CUST-2] Template Product")

    def test_template_without_customer_code(self):
        """The context key keeps the internal reference on templates too.

        Scenario:
            1. Give a product template a customer product code.
            2. Read its name for that customer, with the key set to False.
        Expected:
            - The name starts with the internal reference.
        """
        template = self.template.with_context(
            partner_id=self.customer.id, display_customer_code=False
        )
        self.assertEqual(template.display_name, "[INT-2] Template Product")
