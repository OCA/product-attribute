# Copyright 2021 ACSONE SA/NV
# Copyright 2026 Tecnativa - Carlos Dauden
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import Command

from odoo.addons.base.tests.common import BaseCommon


class TestProductAssortment(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.filter_obj = cls.env["ir.filters"].with_context(product_assortment=True)
        cls.product_obj = cls.env["product.product"]
        cls.partner = cls.env["res.partner"].create({"name": "Test partner"})
        cls.partner2 = cls.env["res.partner"].create({"name": "Test partner 2"})
        # Without partners nor partner domain: never applied to any partner
        cls.assortment = cls.filter_obj.create({"name": "Test Assortment"})

    def test_assortment_products(self):
        services = self.product_obj.search([("type", "=", "service")])
        whitelisted = self.env.ref("product.product_product_7")
        blacklisted = self.env.ref("product.product_product_2")
        excluded_by_domain = self.env.ref("product.product_product_1")
        self.assortment.write(
            {
                "domain": "[('type', '=', 'service')]",
                "whitelist_product_ids": [Command.link(whitelisted.id)],
                "blacklist_product_ids": [Command.link(blacklisted.id)],
                "apply_black_list_product_domain": True,
                "black_list_product_domain": f"[('id', '=', {excluded_by_domain.id})]",
            }
        )
        expected = services - blacklisted - excluded_by_domain + whitelisted
        action = self.assortment.show_products()
        self.assertEqual(self.product_obj.search(action["domain"]), expected)
        self.assertEqual(self.assortment.record_count, len(expected))

    def test_regular_filters_unaffected(self):
        regular_filter = self.env["ir.filters"].create(
            {
                "name": "Regular filter",
                "model_id": "product.product",
                "partner_ids": [Command.link(self.partner.id)],
            }
        )
        filter_ids = [f["id"] for f in self.filter_obj.get_filters("product.product")]
        self.assertIn(regular_filter.id, filter_ids)
        self.assertNotIn(self.assortment.id, filter_ids)
        self.assertFalse(regular_filter.all_partner_ids)
        self.assertFalse(regular_filter.record_count)

    def test_partner_assortments(self):
        action = self.partner2.action_define_product_assortment()
        by_ref = (
            self.env["ir.filters"]
            .with_context(**action["context"])
            .create(
                {
                    "name": "By reference",
                    "partner_domain": "[('ref', '=', 'ASSORTMENT-REF')]",
                }
            )
        )
        by_function = self.filter_obj.create(
            {
                "name": "By job position",
                "partner_domain": "[('function', '=', 'Buyer')]",
                "active": False,
            }
        )
        self.assertEqual(by_ref.model_id, "product.product")
        self.assertEqual(self.env["ir.filters"].search(action["domain"]), by_ref)
        self.assertEqual(by_ref.all_partner_ids, self.partner2)
        # Assortments are saved before the partners are created, as in the UI
        self.env.flush_all()
        new_partner, address = self.env["res.partner"].create(
            [
                {"name": "New partner", "ref": "ASSORTMENT-REF"},
                {"name": "Address", "parent_id": self.partner2.id, "type": "delivery"},
            ]
        )
        self.assertEqual(new_partner.applied_assortment_ids, by_ref)
        self.assertFalse(address.applied_assortment_ids)
        self.partner.ref = "ASSORTMENT-REF"
        self.assertEqual(self.partner.applied_assortment_ids, by_ref)
        self.partner.ref = "OTHER-REF"
        self.assertFalse(self.partner.applied_assortment_ids)
        self.assertEqual(by_ref.all_partner_ids, self.partner2 + new_partner)
        # Fields used only by an unarchived assortment are taken into account
        by_function.active = True
        self.partner.function = "Buyer"
        self.assertEqual(self.partner.applied_assortment_ids, by_function)
        by_function.unlink()
        self.assertNotIn("function", self.filter_obj.get_partner_domain_fields())
