# Copyright 2025 ForgeFlow (https://www.forgeflow.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.addons.base.tests.common import BaseCommon


class TestProductCategoryUoM(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product_tmpl_obj = cls.env["product.template"]
        cls.default_uom = cls.env.ref("uom.product_uom_unit")
        cls.uom = cls.env.ref("uom.product_uom_gram")
        cls.category = cls.env["product.category"].create(
            {"name": "Category Test", "uom_id": cls.uom.id}
        )

    def test_01_create(self):
        """Default UoM taken from the category"""
        product_test = self.product_tmpl_obj.create(
            {"name": "TEST 01", "categ_id": self.category.id}
        )
        product_test._onchange_categ_id_set_uom()
        self.assertEqual(product_test.uom_id, self.uom)

    def test_02_update(self):
        """Update UoM from category"""
        product_test = self.product_tmpl_obj.create({"name": "TEST 02"})
        self.assertEqual(product_test.uom_id, self.default_uom)
        product_test.categ_id = self.category.id
        self.category.update_product_uom()
        self.assertEqual(product_test.uom_id, self.uom)
