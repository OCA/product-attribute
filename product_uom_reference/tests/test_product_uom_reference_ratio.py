# Copyright 2025 Binhex <https://www.binhex.cloud>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from lxml import etree

from odoo.exceptions import ValidationError
from odoo.tests import Form, new_test_user, tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestProductUomReferenceRatio(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ProductObj = cls.env["product.product"]
        cls.ProductTemplateObj = cls.env["product.template"]
        cls.ProductUomReferenceObj = cls.env["product.uom.reference"]
        cls.uom_kg = cls.env.ref("uom.product_uom_kgm")
        cls.uom_lb = cls.env.ref("uom.product_uom_lb")

    def create_product_uom_reference(self, equal_reference=False):
        product_uom_reference = self.ProductUomReferenceObj.create(
            {
                "name": "Reference Beef",
                "uom_id": self.uom_kg.id,
                "uom_reference_id": self.uom_kg.id
                if equal_reference
                else self.uom_lb.id,
                "ratio": 2.0,
            }
        )
        return product_uom_reference

    def test_compute_display_name(self):
        product_uom_reference = self.create_product_uom_reference()
        self.assertIn(
            f"[{self.uom_kg.name}-{self.uom_lb.name}]",
            product_uom_reference.display_name,
        )

    def test_check_uom_reference(self):
        with self.assertRaises(ValidationError):
            self.create_product_uom_reference(True)

    def test_configure_uom_reference_in_product(self):
        product_uom_reference = self.create_product_uom_reference()
        product_tmpl_form = Form(
            self.env["product.template"].with_context(
                default_type="consu",
            )
        )
        product_tmpl_form.name = "Beef"
        product_tmpl_form.list_price = 100
        product_tmpl_form.uom_id = self.uom_kg
        product_tmpl_form.uom_reference_id = product_uom_reference
        product_tmpl = product_tmpl_form.save()
        self.assertEqual(product_tmpl.uom_reference_id, product_uom_reference)

    def _get_product_template_form_arch(self, user):
        view = self.env.ref("product.product_template_only_form_view")
        res = (
            self.env["product.template"]
            .with_user(user)
            .get_view(view_id=view.id, view_type="form")
        )
        return etree.fromstring(res["arch"])

    def test_uom_reference_view_groups(self):
        # The UoM setting makes every internal user inherit the UoM group
        self.env.ref("base.group_user").implied_ids -= self.env.ref("uom.group_uom")
        user = new_test_user(
            self.env, "uom_reference_no_uom_user", groups="base.group_user"
        )
        uom_user = new_test_user(
            self.env,
            "uom_reference_uom_user",
            groups="base.group_user,uom.group_uom",
        )
        self.assertTrue(user.has_group("base.group_user"))
        self.assertFalse(user.has_group("uom.group_uom"))
        self.assertTrue(uom_user.has_group("base.group_user"))
        self.assertTrue(uom_user.has_group("uom.group_uom"))
        label_xpath = "//label[@for='uom_reference_id']"
        div_xpath = "//div[@name='uom_reference_ratio']"
        # Odoo may add an invisible placeholder for the field itself, so check the
        # label and its wrapper instead of the absence of the field
        arch = self._get_product_template_form_arch(user)
        self.assertFalse(arch.xpath(label_xpath))
        self.assertFalse(arch.xpath(div_xpath))
        arch = self._get_product_template_form_arch(uom_user)
        self.assertEqual(len(arch.xpath(label_xpath)), 1)
        self.assertEqual(len(arch.xpath(div_xpath)), 1)
        self.assertEqual(
            len(arch.xpath(f"{div_xpath}/field[@name='uom_reference_id']")), 1
        )
