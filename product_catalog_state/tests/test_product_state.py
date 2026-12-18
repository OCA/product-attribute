# Copyright 2026 ACSONE SA/NV
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo.fields import Command

from odoo.addons.base.tests.common import BaseCommon


class ProductCatalogStateTest(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.attribute = cls.env["product.attribute"].create(
            {
                "name": "Attribute",
                "value_ids": [
                    Command.create({"name": "1"}),
                    Command.create({"name": "2"}),
                    Command.create({"name": "3"}),
                ],
            }
        )
        (
            cls.size_attribute_1,
            cls.size_attribute_2,
            cls.size_attribute_3,
        ) = cls.attribute.value_ids
        cls.product = cls.env["product.product"].create(
            {
                "name": "Test 1",
            }
        )
        cls.product_2 = cls.env["product.product"].create(
            {
                "name": "Test 2",
            }
        )
        cls.template = cls.product.product_tmpl_id

        cls.env["product.template.attribute.line"].create(
            [
                {
                    "product_tmpl_id": cls.product.product_tmpl_id.id,
                    "attribute_id": cls.attribute.id,
                    "value_ids": [(6, 0, cls.attribute.value_ids.ids)],
                }
            ]
        )

    def test_state(self):
        self.assertEqual("normal", self.template.product_variant_ids[0].catalog_state)
        self.assertFalse(self.template.catalog_state)
        self.assertEqual("normal", self.product_2.product_tmpl_id.catalog_state)
        self.product_2.product_tmpl_id.catalog_state = "obsolete"
        self.assertEqual("obsolete", self.product_2.catalog_state)
