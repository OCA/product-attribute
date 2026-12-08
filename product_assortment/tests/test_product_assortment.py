# Copyright 2021 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from psycopg2 import IntegrityError

from odoo.tests.common import TransactionCase
from odoo.tools.misc import mute_logger


class TestProductAssortment(TransactionCase):
    def setUp(self):
        super().setUp()
        self.filter_obj = self.env["ir.filters"]
        self.product_obj = self.env["product.product"]
        self.assortment = self.filter_obj.create(
            {
                "name": "Test Assortment",
                "model_id": "product.product",
                "is_assortment": True,
                "domain": [],
            }
        )
        self.partner = self.env["res.partner"].create({"name": "Test partner"})
        self.partner2 = self.env["res.partner"].create({"name": "Test partner 2"})

    def test_assortment(self):
        products = self.product_obj.search([])
        domain = self.assortment._get_eval_domain()
        products_filtered = self.product_obj.search(domain)
        self.assertEqual(products.ids, products_filtered.ids)

        # reduce assortment to services products
        domain = [("type", "=", "service")]
        self.assortment.domain = domain

        products = self.product_obj.search(domain)
        domain = self.assortment._get_eval_domain()
        products_filtered = self.product_obj.search(domain)
        self.assertEqual(products.ids, products_filtered.ids)

        # include one product not in initial filter
        included_product = self.env.ref("product.product_product_7")
        self.assortment.write({"whitelist_product_ids": [(4, included_product.id)]})
        domain = self.assortment._get_eval_domain()
        products_filtered = self.product_obj.search(domain)
        self.assertIn(included_product.id, products_filtered.ids)

        # exclude one product not in initial filter
        excluded_product = self.env.ref("product.product_product_2")
        domain = self.assortment._get_eval_domain()
        products_filtered = self.product_obj.search(domain)
        self.assertIn(excluded_product.id, products_filtered.ids)
        self.assortment.write({"blacklist_product_ids": [(4, excluded_product.id)]})
        domain = self.assortment._get_eval_domain()
        products_filtered = self.product_obj.search(domain)
        self.assertNotIn(excluded_product.id, products_filtered.ids)

    def test_assortment_not_available_search_view(self):
        model = self.env.ref("product.model_product_product")
        filters = self.filter_obj.get_filters(model.id)
        self.assertFalse(filters)

    def test_create_assortment_with_context(self):
        assortment = self.filter_obj.with_context(product_assortment=True).create(
            {"name": "Test Assortment Context", "domain": []}
        )
        self.assertTrue(assortment.is_assortment)
        self.assertEqual(assortment.model_id, "product.product")

    @mute_logger("odoo.sql_db")
    def test_create_assortment_without_context(self):
        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            self.filter_obj.with_context(product_assortment=False).create(
                {"name": "Test Assortment No Context", "domain": []}
            )

    def test_search_assortment_with_partner(self):
        self.filter_obj.with_context(product_assortment=True).create(
            {
                "name": "Test Assortment Partner",
                "domain": [],
                "partner_ids": [(4, self.partner.id)],
            }
        )
        search_domain = self.partner.action_define_product_assortment()["domain"]
        self.assertEqual(
            search_domain,
            [
                ("all_partner_ids", "in", [self.partner.id]),
                ("is_assortment", "=", True),
            ],
        )

    def test_product_assortment_view(self):
        included_product = self.env.ref("product.product_product_7")
        self.assortment.write({"whitelist_product_ids": [(4, included_product.id)]})
        res = self.assortment.show_products()
        self.assertEqual(res["domain"], [(1, "=", 1)])

    def test_product_assortment_view_with_black_list(self):
        excluded_product = self.env.ref("product.product_product_7")
        self.assortment.write(
            {
                "blacklist_product_ids": [(4, excluded_product.id)],
            }
        )
        res = self.assortment.show_products()
        self.assertEqual(res["domain"], [("id", "not in", excluded_product.ids)])

    def test_product_assortment_mixed_view(self):
        included_product = self.env.ref("product.product_product_7")
        excluded_product = self.env.ref("product.product_product_2")
        self.assortment.write(
            {
                "whitelist_product_ids": [(4, included_product.id)],
                "blacklist_product_ids": [(4, excluded_product.id)],
            }
        )
        res = self.assortment.show_products()
        self.assertEqual(res["domain"], [("id", "not in", excluded_product.ids)])

    def test_product_assortment_filter_combination(self):
        """Combine a whitelisted and a blacklisted product in order
        to validate the combination of both filters. The result should be a
        simple domain with the excluded product.
        """
        # Add a default no product filter to the assortment
        self.assortment.write({"domain": [("id", "=", 0)]})
        included_product = self.env.ref("product.product_product_7")
        self.assortment.write({"whitelist_product_ids": [(4, included_product.id)]})
        excluded_product = self.env.ref("product.product_product_2")
        self.assortment.write({"blacklist_product_ids": [(4, excluded_product.id)]})
        res = self.assortment.show_products()
        self.assertIn(("id", "not in", [excluded_product.id]), res["domain"])
        self.assertIn(("id", "in", [included_product.id]), res["domain"])

    def test_record_count(self):
        products = self.product_obj.search([])
        self.assertEqual(self.assortment.record_count, len(products))

        # reduce assortment to services products
        domain = [("type", "=", "service")]
        self.assortment.domain = domain

        products = self.product_obj.search(domain)
        domain = self.assortment._get_eval_domain()
        products_filtered = self.product_obj.search(domain)
        self.assortment.invalidate_recordset()
        self.assertEqual(self.assortment.record_count, len(products_filtered))

    def test_assortment_with_partner_domain(self):
        assortment = self.filter_obj.with_context(product_assortment=True).create(
            {
                "name": "Test Assortment Partner domain",
                "partner_domain": f"[('id', '=', '{self.partner.id}')]",
                "partner_ids": [(4, self.partner2.id)],
            }
        )
        self.assertEqual(assortment.all_partner_ids, self.partner + self.partner2)

    def test_assortment_without_partner_domain(self):
        """An empty partner domain does not apply the assortment to all partners."""
        assortment = self.filter_obj.with_context(product_assortment=True).create(
            {
                "name": "Test Assortment without partner domain",
                "partner_ids": [(4, self.partner2.id)],
            }
        )
        self.assertEqual(assortment.partner_domain, "[]")
        self.assertEqual(assortment.all_partner_ids, self.partner2)

    def test_assortment_update_with_multiple_partner(self):
        assortment = self.filter_obj.with_context(product_assortment=True).create(
            {
                "name": "Test Assortment multiple partner",
                "partner_domain": "[('name', '=', 'Test partner updated')]",
                "partner_ids": [(4, self.partner.id), (4, self.partner2.id)],
            }
        )
        self.partner.name = "Test partner updated"
        self.assertIn(assortment.id, self.partner.applied_assortment_ids.ids)
        self.assertEqual(assortment.all_partner_ids, self.partner + self.partner2)

    def test_assortment_applied_on_partner_create(self):
        assortment = self.filter_obj.with_context(product_assortment=True).create(
            {
                "name": "Test Assortment partner create",
                "partner_domain": "[('name', '=', 'Created partner')]",
            }
        )
        partner = self.env["res.partner"].create({"name": "Created partner"})
        self.assertIn(assortment, partner.applied_assortment_ids)

    def test_assortment_with_black_list_product_domain(self):
        excluded_product = self.env.ref("product.product_product_7")
        assortment = self.filter_obj.with_context(product_assortment=True).create(
            {
                "name": "Test Assortment black product domain",
                "domain": [],
                "partner_ids": [(4, self.partner2.id)],
                "apply_black_list_product_domain": True,
                "black_list_product_domain": [("id", "=", excluded_product.id)],
            }
        )
        allowed_products = self.env["product.product"].search(
            assortment._get_eval_domain()
        )
        self.assertNotIn(excluded_product, allowed_products)

    def _create_user(self, login, manager=False, admin=False):
        groups = [self.env.ref("base.group_user").id]
        if manager:
            groups.append(
                self.env.ref("product_assortment.group_product_assortment_manager").id
            )
        if admin:
            groups.append(self.env.ref("base.group_system").id)
        return (
            self.env["res.users"]
            .with_context(no_reset_password=True)
            .create(
                {
                    "name": login,
                    "login": login,
                    "email": f"{login}@example.org",
                    "groups_id": [(6, 0, groups)],
                }
            )
        )

    def test_search_hidden_for_non_manager(self):
        """Non-manager users must not see assortment filters when searching."""
        user = self._create_user("assortment_non_manager")
        filter_model = self.filter_obj.with_user(user)
        domain = [("id", "=", self.assortment.id)]
        self.assertFalse(filter_model.search(domain))
        self.assertEqual(filter_model.search_count(domain), 0)

    def test_search_visible_for_manager(self):
        """Manager users can see assortment filters when searching."""
        user = self._create_user("assortment_manager", manager=True)
        filter_model = self.filter_obj.with_user(user)
        domain = [("id", "=", self.assortment.id)]
        self.assertIn(self.assortment.id, filter_model.search(domain).ids)
        self.assertEqual(filter_model.search_count(domain), 1)

    def test_search_visible_for_admin(self):
        """Administrators (Settings) keep full access to assortment filters.

        This is required so automated processes running as a non-superuser
        administrator (e.g. the pricelist assortment cron) can still read the
        filters, consistent with the base ``ir.filters`` security.
        """
        user = self._create_user("assortment_admin", admin=True)
        filter_model = self.filter_obj.with_user(user)
        domain = [("id", "=", self.assortment.id)]
        self.assertIn(self.assortment.id, filter_model.search(domain).ids)
        self.assertEqual(filter_model.search_count(domain), 1)
        # Reading a field must not raise an AccessError either
        self.assertTrue(self.assortment.with_user(user).active)
