# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo_test_helper import FakeModelLoader

from odoo.fields import Command
from odoo.tests import TransactionCase


class TestTemplateSecondaryUomSync(TransactionCase, FakeModelLoader):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.loader = FakeModelLoader(cls.env, cls.__module__)
        cls.loader.backup_registry()
        from .models import ProductProductFake, ProductTemplateFake

        cls.loader.update_registry((ProductTemplateFake, ProductProductFake))
        cls.uom_unit = cls.env.ref("uom.product_uom_unit")
        cls.attribute = cls.env["product.attribute"].create(
            {
                "name": "Color",
                "value_ids": [
                    Command.create({"name": "Red"}),
                    Command.create({"name": "Blue"}),
                    Command.create({"name": "Green"}),
                ],
            }
        )
        cls.red, cls.blue, cls.green = cls.attribute.value_ids
        cls.template = cls.env["product.template"].create(
            {
                "name": "Test",
                "uom_id": cls.uom_unit.id,
                "uom_po_id": cls.uom_unit.id,
                "attribute_line_ids": [
                    Command.create(
                        {
                            "attribute_id": cls.attribute.id,
                            "value_ids": [Command.set((cls.red + cls.blue).ids)],
                        }
                    )
                ],
            }
        )
        cls.unit_a = cls._create_secondary_unit("A", 5)
        cls.unit_b = cls._create_secondary_unit("B", 10)

    @classmethod
    def tearDownClass(cls):
        cls.loader.restore_registry()
        super().tearDownClass()

    @classmethod
    def _create_secondary_unit(cls, code, factor, template=None, variant=None):
        return cls.env["product.secondary.unit"].create(
            {
                "code": code,
                "name": f"box {factor}",
                "product_tmpl_id": (template or cls.template).id,
                "product_id": variant.id if variant else False,
                "uom_id": cls.uom_unit.id,
                "factor": factor,
            }
        )

    def _variant(self, value):
        variants = self.template.with_context(active_test=False).product_variant_ids
        return variants.filtered(
            lambda v: value
            in v.product_template_attribute_value_ids.product_attribute_value_id
        )

    def test_archived_variants(self):
        """Archived variants are written, and an archived template still shows them."""
        red, blue = self._variant(self.red), self._variant(self.blue)
        blue.action_archive()
        self.template.fake_secondary_uom_id = self.unit_a
        self.assertEqual(blue.fake_secondary_uom_id, self.unit_a)
        blue.fake_secondary_uom_id = self.unit_b
        warning = self.template._onchange_template_secondary_uom_field(
            "fake_secondary_uom_id"
        )
        self.assertIn(self.unit_b.name, warning["warning"]["message"])
        # Only active variants are mirrored on an active template
        self.assertEqual(self.template.fake_secondary_uom_id, self.unit_a)
        blue.fake_secondary_uom_id = self.unit_a
        self.template.action_archive()
        self.assertFalse(red.active)
        self.assertEqual(self.template.fake_secondary_uom_id, self.unit_a)

    def test_new_variants(self):
        """Variants created after the template get its template-level unit."""
        new_template = self.env["product.template"].create(
            {"name": "Created with unit", "fake_secondary_uom_id": self.unit_a.id}
        )
        self.assertEqual(
            new_template.product_variant_ids.fake_secondary_uom_id, self.unit_a
        )
        self.template.fake_secondary_uom_id = self.unit_a
        self.template.attribute_line_ids.value_ids += self.green
        self.assertEqual(self._variant(self.green).fake_secondary_uom_id, self.unit_a)
        self.assertEqual(self.template.fake_secondary_uom_id, self.unit_a)

    def test_new_variant_without_variant_specific_unit(self):
        """A unit specific to one variant is not given to new variants."""
        red = self._variant(self.red)
        unit_red = self._create_secondary_unit("R", 20, variant=red)
        self.template.fake_secondary_uom_id = unit_red
        self.template.attribute_line_ids.value_ids += self.green
        self.assertFalse(self._variant(self.green).fake_secondary_uom_id)
