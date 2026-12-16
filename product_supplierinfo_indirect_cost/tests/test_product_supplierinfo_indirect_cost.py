from odoo.addons.base.tests.common import BaseCommon


class TestProductSupplierinfoIndirectCost(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create(
            {
                "name": "Test Product",
            }
        )
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Test Vendor",
            }
        )

    def _create_supplierinfo(self, **vals):
        return self.env["product.supplierinfo"].create(
            {
                "product_tmpl_id": self.product.product_tmpl_id.id,
                "partner_id": self.partner.id,
                **vals,
            }
        )

    def test_indirect_cost_amount_computation(self):
        supplierinfo = self._create_supplierinfo(
            price=100.0, indirect_cost_percent=10.0
        )
        self.assertEqual(supplierinfo.indirect_cost_amount, 10.0)

    def test_indirect_cost_amount_recomputed_on_change(self):
        supplierinfo = self._create_supplierinfo(
            price=100.0, indirect_cost_percent=10.0
        )
        supplierinfo.price = 200.0
        self.assertEqual(supplierinfo.indirect_cost_amount, 20.0)
        supplierinfo.indirect_cost_percent = 5.0
        self.assertEqual(supplierinfo.indirect_cost_amount, 10.0)

    def test_indirect_cost_amount_zero(self):
        supplierinfo = self._create_supplierinfo(price=100.0)
        self.assertEqual(supplierinfo.indirect_cost_amount, 0.0)
        supplierinfo.indirect_cost_percent = 10.0
        supplierinfo.price = 0.0
        self.assertEqual(supplierinfo.indirect_cost_amount, 0.0)
