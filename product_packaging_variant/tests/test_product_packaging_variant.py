# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tools import mute_logger

from odoo.addons.product.tests.common import ProductVariantsCommon


class TestProductPackagingVariant(ProductVariantsCommon):
    """Tests for the variant-specific packagings."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.template = cls.product_template_sofa
        cls.red = cls.product_sofa_red
        cls.blue = cls.product_sofa_blue
        cls.green = cls.product_sofa_green
        cls.uom_gross = cls.env["uom.uom"].create(
            {
                "name": "Gross",
                "relative_factor": 144,
                "relative_uom_id": cls.uom_unit.id,
            }
        )

    def _create_chair(self, **vals):
        """Create a chair in sizes S and M."""
        sizes = self.size_attribute_s | self.size_attribute_m
        return self.env["product.template"].create(
            {
                "name": "Chair",
                "uom_id": self.uom_unit.id,
                "attribute_line_ids": [
                    Command.create(
                        {
                            "attribute_id": self.size_attribute.id,
                            "value_ids": [Command.set(sizes.ids)],
                        }
                    )
                ],
                **vals,
            }
        )

    def test_packaging_added_to_one_variant_only(self):
        """A packaging added on a variant is not added to the other variants.

        Scenario:
            1. Add a dozen packaging to the red variant.
        Expected:
            - Only the red variant has the dozen.
            - The product's packagings show the dozen.
        """
        self.red.packaging_ids = [Command.create({"uom_id": self.uom_dozen.id})]
        self.assertEqual(self.red.uom_ids, self.uom_dozen)
        self.assertFalse(self.blue.packaging_ids)
        self.assertFalse(self.green.packaging_ids)
        self.assertEqual(self.template.uom_ids, self.uom_dozen)

    def test_packaging_changed_on_one_variant_only(self):
        """Changing a variant's packaging unit leaves the other variants alone.

        Scenario:
            1. Give a dozen packaging to every variant.
            2. Change the red variant's dozen to a pack of 6.
        Expected:
            - The red variant has the pack of 6, the others keep the dozen.
            - The product's packagings show both.
        """
        self.template.uom_ids = self.uom_dozen
        self.red.packaging_ids.uom_id = self.uom_pack_6
        self.assertEqual(self.red.uom_ids, self.uom_pack_6)
        self.assertEqual(self.blue.uom_ids, self.uom_dozen)
        self.assertEqual(self.green.uom_ids, self.uom_dozen)
        self.assertEqual(self.template.uom_ids, self.uom_dozen | self.uom_pack_6)

    def test_packaging_removed_from_one_variant_only(self):
        """Removing a variant's packaging leaves the other variants alone.

        Scenario:
            1. Give a dozen packaging to every variant.
            2. Remove it from the red variant.
        Expected:
            - The red variant has no packaging, the others keep the dozen.
            - The product's packagings still show the dozen.
        """
        self.template.uom_ids = self.uom_dozen
        with mute_logger("odoo.models.unlink"):
            self.red.packaging_ids.unlink()
        self.assertFalse(self.red.uom_ids)
        self.assertEqual(self.blue.uom_ids, self.uom_dozen)
        self.assertEqual(self.green.uom_ids, self.uom_dozen)
        self.assertEqual(self.template.uom_ids, self.uom_dozen)

    def test_variant_uom_ids(self):
        """Setting a variant's packaging units manages its packagings.

        Scenario:
            1. Set the dozen and the pack of 6 as the red variant's units.
            2. Replace them with the gross.
        Expected:
            - After each step, the red variant has a packaging for each unit,
              and the other variants have none.
        """
        self.red.uom_ids = self.uom_dozen | self.uom_pack_6
        self.assertEqual(
            self.red.packaging_ids.uom_id, self.uom_dozen | self.uom_pack_6
        )
        with mute_logger("odoo.models.unlink"):
            self.red.uom_ids = self.uom_gross
        self.assertEqual(self.red.packaging_ids.uom_id, self.uom_gross)
        self.assertFalse((self.blue | self.green).packaging_ids)

    def test_template_uom_ids_applies_the_change(self):
        """Editing the product's packagings only applies what changed.

        Scenario:
            1. Give a dozen packaging to the red variant and a pack of 6 to the
               blue one.
            2. On the product, add the gross.
            3. On the product, remove the pack of 6.
        Expected:
            - After step 2, every variant has the gross, and the red and blue
              variants keep their own packaging.
            - After step 3, the blue variant only has the gross, and the red
              variant still has its dozen.
        """
        self.red.uom_ids = self.uom_dozen
        self.blue.uom_ids = self.uom_pack_6
        self.template.uom_ids |= self.uom_gross
        self.assertEqual(self.red.uom_ids, self.uom_dozen | self.uom_gross)
        self.assertEqual(self.blue.uom_ids, self.uom_pack_6 | self.uom_gross)
        self.assertEqual(self.green.uom_ids, self.uom_gross)
        with mute_logger("odoo.models.unlink"):
            self.template.uom_ids -= self.uom_pack_6
        self.assertEqual(self.red.uom_ids, self.uom_dozen | self.uom_gross)
        self.assertEqual(self.blue.uom_ids, self.uom_gross)
        self.assertEqual(self.green.uom_ids, self.uom_gross)

    def test_template_uom_ids_removes_from_every_variant(self):
        """A packaging removed from the product leaves all the variants.

        Scenario:
            1. Give a dozen packaging to every variant, and a pack of 6 to the
               red and blue ones.
            2. On the product, remove the pack of 6.
        Expected:
            - No variant has the pack of 6 anymore.
        """
        self.template.uom_ids = self.uom_dozen
        (self.red | self.blue).uom_ids = self.uom_dozen | self.uom_pack_6
        with mute_logger("odoo.models.unlink"):
            self.template.uom_ids -= self.uom_pack_6
        self.assertEqual(self.template.uom_ids, self.uom_dozen)
        for variant in self.red | self.blue | self.green:
            self.assertEqual(variant.uom_ids, self.uom_dozen)

    def test_new_variant_gets_product_packagings(self):
        """A new variant starts with all the packagings of the product.

        Scenario:
            1. Give a dozen packaging to the red variant and a pack of 6 to the
               blue one.
            2. Add the size attribute, which creates new variants.
        Expected:
            - Each new variant has the dozen and the pack of 6.
        """
        self.red.uom_ids = self.uom_dozen
        self.blue.uom_ids = self.uom_pack_6
        with mute_logger("odoo.models.unlink"):
            self.template.attribute_line_ids = [
                Command.create(
                    {
                        "attribute_id": self.size_attribute.id,
                        "value_ids": [Command.set(self.size_attribute.value_ids.ids)],
                    }
                )
            ]
        for variant in self.template.product_variant_ids:
            self.assertEqual(variant.uom_ids, self.uom_dozen | self.uom_pack_6)

    def test_available_uoms(self):
        """The available units of a variant are its unit and its packagings."""
        self._enable_uom()
        self.red.uom_ids = self.uom_dozen
        self.assertEqual(self.red._get_available_uoms(), self.uom_unit | self.uom_dozen)
        self.assertTrue(self.red._has_multiple_uoms())
        self.assertEqual(self.blue._get_available_uoms(), self.uom_unit)
        self.assertFalse(self.blue._has_multiple_uoms())
        self.assertTrue(self.template._has_multiple_uoms())

    def test_single_variant_product(self):
        """On a single-variant product, the product and its variant match.

        Scenario:
            1. On a product without variants, set a dozen packaging from the
               product.
            2. Replace it with a pack of 6 from the variant.
        Expected:
            - After each step, the product and its variant show the same
              packagings.
        """
        template = self.product.product_tmpl_id
        template.uom_ids = self.uom_dozen
        self.assertEqual(self.product.uom_ids, self.uom_dozen)
        with mute_logger("odoo.models.unlink"):
            self.product.uom_ids = self.uom_pack_6
        self.assertEqual(template.uom_ids, self.uom_pack_6)

    def test_template_uom_ids_replaced(self):
        """Replacing the product's packagings keeps, removes and adds at once.

        Scenario:
            1. Give a dozen packaging to every variant, and a pack of 6 to the
               red one.
            2. On the product, replace the packagings with the dozen and the
               gross.
        Expected:
            - Every variant has the dozen and the gross, and the red one lost
              its pack of 6.
        """
        self.template.uom_ids = self.uom_dozen
        self.red.uom_ids |= self.uom_pack_6
        with mute_logger("odoo.models.unlink"):
            self.template.uom_ids = [Command.set((self.uom_dozen | self.uom_gross).ids)]
        for variant in self.red | self.blue | self.green:
            self.assertEqual(variant.uom_ids, self.uom_dozen | self.uom_gross)

    def test_template_uom_ids_cleared(self):
        """Clearing the product's packagings removes them from every variant.

        Scenario:
            1. Give a dozen packaging to the red variant and a pack of 6 to the
               blue one.
            2. On the product, clear the packagings.
        Expected:
            - No variant has a packaging anymore.
        """
        self.red.uom_ids = self.uom_dozen
        self.blue.uom_ids = self.uom_pack_6
        with mute_logger("odoo.models.unlink"):
            self.template.uom_ids = False
        self.assertFalse(self.template.product_variant_ids.packaging_ids)

    def test_template_edit_keeps_existing_packagings(self):
        """Editing the product's packagings leaves the existing ones untouched.

        Scenario:
            1. Give a dozen packaging with a barcode to the red variant.
            2. On the product, add the gross.
        Expected:
            - The red variant keeps the same dozen packaging, with its barcode.
        """
        self.red.uom_ids = self.uom_dozen
        packaging = self.red.packaging_ids
        barcode = self.env["product.uom"].create(
            {
                "product_id": self.red.id,
                "uom_id": self.uom_dozen.id,
                "barcode": "4006381333931",
            }
        )
        self.template.uom_ids |= self.uom_gross
        self.assertIn(packaging, self.red.packaging_ids)
        self.assertEqual(packaging.barcode_ids, barcode)

    def test_template_edit_on_several_products(self):
        """Editing the packagings of several products applies to each one.

        Scenario:
            1. Give a dozen packaging to the red sofa only. The chair, with two
               sizes, has no packaging.
            2. On the sofa and the chair at once, add the gross.
        Expected:
            - Every variant of both products has the gross.
            - Only the red sofa has the dozen.
        """
        chair = self._create_chair()
        self.red.uom_ids = self.uom_dozen
        (self.template | chair).write({"uom_ids": [Command.link(self.uom_gross.id)]})
        self.assertEqual(self.red.uom_ids, self.uom_dozen | self.uom_gross)
        for variant in (self.blue | self.green) + chair.product_variant_ids:
            self.assertEqual(variant.uom_ids, self.uom_gross)

    def test_create_template_with_variants_and_uom_ids(self):
        """A product created with variants and packagings gives them to all.

        Scenario:
            1. Create a product with two sizes and the dozen and pack of 6.
        Expected:
            - Both variants have the dozen and the pack of 6.
        """
        template = self._create_chair(
            uom_ids=[Command.set((self.uom_dozen | self.uom_pack_6).ids)]
        )
        self.assertEqual(len(template.product_variant_ids), 2)
        for variant in template.product_variant_ids:
            self.assertEqual(variant.uom_ids, self.uom_dozen | self.uom_pack_6)

    def test_create_variant_with_uom_ids(self):
        """A variant created with packagings gets them, and so does its product."""
        variant = self.env["product.product"].create(
            {
                "name": "Stool",
                "uom_id": self.uom_unit.id,
                "uom_ids": [Command.set(self.uom_dozen.ids)],
            }
        )
        self.assertEqual(variant.packaging_ids.uom_id, self.uom_dozen)
        self.assertEqual(variant.product_tmpl_id.uom_ids, self.uom_dozen)

    def test_variant_deleted(self):
        """Deleting the only variant with a packaging removes it from the product.

        Scenario:
            1. Give a dozen packaging to the red variant and a pack of 6 to
               every variant.
            2. Delete the red variant.
        Expected:
            - The product only shows the pack of 6.
        """
        self.template.uom_ids = self.uom_pack_6
        self.red.uom_ids |= self.uom_dozen
        with mute_logger("odoo.models.unlink"):
            self.red.unlink()
        self.assertEqual(self.template.uom_ids, self.uom_pack_6)

    def test_archived_variant_left_alone(self):
        """Archived variants do not count, and are left alone.

        Scenario:
            1. Give a dozen packaging to the red variant and a pack of 6 to
               every variant, then archive the red one.
            2. On the product, remove the pack of 6 and add the gross.
            3. Restore the red variant.
        Expected:
            - After step 1, the product no longer shows the dozen.
            - The red variant comes back with its dozen and pack of 6, without
              the gross.
            - The product shows the dozen and the pack of 6 again, from the red
              variant.
        """
        self.template.uom_ids = self.uom_pack_6
        self.red.uom_ids |= self.uom_dozen
        self.red.action_archive()
        self.assertEqual(self.template.uom_ids, self.uom_pack_6)
        with mute_logger("odoo.models.unlink"):
            self.template.uom_ids = self.uom_gross
        self.red.action_unarchive()
        self.assertEqual(self.red.uom_ids, self.uom_dozen | self.uom_pack_6)
        self.assertEqual(
            self.template.uom_ids, self.uom_dozen | self.uom_pack_6 | self.uom_gross
        )

    def test_search_variant_uom_ids(self):
        """Variants are found by their own packagings.

        Scenario:
            1. Give a dozen packaging to the red variant only.
            2. Search the sofa variants by packaging.
        Expected:
            - Searching for the dozen, or for any packaging, finds the red one.
            - Searching without the dozen, or without any packaging, finds the
              blue and green ones.
        """
        self.red.uom_ids = self.uom_dozen
        products = self.env["product.product"]
        sofa = [("product_tmpl_id", "=", self.template.id)]
        with_dozen = products.search([*sofa, ("uom_ids", "in", self.uom_dozen.ids)])
        without_dozen = products.search(
            [*sofa, ("uom_ids", "not in", self.uom_dozen.ids)]
        )
        with_any = products.search([*sofa, ("uom_ids", "!=", False)])
        without_any = products.search([*sofa, ("uom_ids", "=", False)])
        self.assertEqual(with_dozen, self.red)
        self.assertEqual(without_dozen, self.blue | self.green)
        self.assertEqual(with_any, self.red)
        self.assertEqual(without_any, self.blue | self.green)
