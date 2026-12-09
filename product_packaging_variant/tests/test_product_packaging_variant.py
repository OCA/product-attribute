# Copyright 2026 Camptocamp SA (https://www.camptocamp.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import Form
from odoo.tools import mute_logger

from odoo.addons.product.tests.common import ProductVariantsCommon

from ..hooks import split_packagings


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
        """A packaging added on a variant is an extra packaging of that variant.

        Scenario:
            1. Add a dozen packaging to the red variant.
        Expected:
            - Only the red variant has the dozen, as an extra packaging.
            - The product does not share it with its variants.
        """
        self.red.packaging_ids = [Command.create({"uom_id": self.uom_dozen.id})]
        self.assertEqual(self.red.uom_ids, self.uom_dozen)
        self.assertEqual(self.red.extra_uom_ids, self.uom_dozen)
        self.assertFalse(self.blue.packaging_ids)
        self.assertFalse(self.green.packaging_ids)
        self.assertFalse(self.template.uom_ids)

    def test_packaging_changed_on_one_variant_only(self):
        """Changing a variant's packaging unit leaves the other variants alone.

        Scenario:
            1. Share a dozen packaging with every variant.
            2. Change the red variant's dozen to a pack of 6.
        Expected:
            - The red variant has the pack of 6, the others keep the dozen.
            - The dozen is no longer shared: it is an extra packaging of the
              blue and green variants.
        """
        self.template.uom_ids = self.uom_dozen
        self.red.packaging_ids.uom_id = self.uom_pack_6
        self.assertEqual(self.red.uom_ids, self.uom_pack_6)
        self.assertEqual(self.blue.uom_ids, self.uom_dozen)
        self.assertEqual(self.green.uom_ids, self.uom_dozen)
        self.assertFalse(self.template.uom_ids)
        self.assertEqual(self.blue.extra_uom_ids, self.uom_dozen)

    def test_packaging_removed_from_one_variant_only(self):
        """Removing a variant's packaging leaves the other variants alone.

        Scenario:
            1. Share a dozen packaging with every variant.
            2. Remove it from the red variant.
        Expected:
            - The red variant has no packaging, the others keep the dozen, as
              an extra packaging.
        """
        self.template.uom_ids = self.uom_dozen
        with mute_logger("odoo.models.unlink"):
            self.red.packaging_ids.unlink()
        self.assertFalse(self.red.uom_ids)
        self.assertEqual(self.blue.uom_ids, self.uom_dozen)
        self.assertEqual(self.green.uom_ids, self.uom_dozen)
        self.assertFalse(self.template.uom_ids)

    def test_variant_extra_uom_ids_replaced(self):
        """Setting a variant's extra packagings manages its packagings.

        Scenario:
            1. Set the dozen and the pack of 6 as the red variant's extra
               packagings.
            2. Replace them with the gross.
        Expected:
            - After each step, the red variant has a packaging for each unit,
              and the other variants have none.
        """
        self.red.extra_uom_ids = self.uom_dozen | self.uom_pack_6
        self.assertEqual(
            self.red.packaging_ids.uom_id, self.uom_dozen | self.uom_pack_6
        )
        with mute_logger("odoo.models.unlink"):
            self.red.extra_uom_ids = self.uom_gross
        self.assertEqual(self.red.packaging_ids.uom_id, self.uom_gross)
        self.assertFalse((self.blue | self.green).packaging_ids)

    def test_variant_extra_uom_ids(self):
        """Setting a variant's extra packagings manages its packagings.

        Scenario:
            1. Share the gross with every variant.
            2. Set the dozen as the red variant's extra packaging.
        Expected:
            - The red variant has the gross and the dozen.
            - The other variants only have the gross.
        """
        self.template.uom_ids = self.uom_gross
        self.red.extra_uom_ids = self.uom_dozen
        self.assertEqual(self.red.packaging_ids.uom_id, self.uom_gross | self.uom_dozen)
        self.assertEqual(self.blue.packaging_ids.uom_id, self.uom_gross)

    def test_template_uom_ids_shared(self):
        """The product's packagings are shared by all its variants.

        Scenario:
            1. Give a dozen packaging to the red variant and a pack of 6 to the
               blue one.
            2. On the product, add the gross.
            3. On the product, remove the gross.
        Expected:
            - After step 2, every variant has the gross, and the red and blue
              variants keep their extra packaging.
            - After step 3, no variant has the gross, and the red and blue
              variants still have their extra packaging.
        """
        self.red.extra_uom_ids = self.uom_dozen
        self.blue.extra_uom_ids = self.uom_pack_6
        self.template.uom_ids |= self.uom_gross
        self.assertEqual(self.red.uom_ids, self.uom_dozen | self.uom_gross)
        self.assertEqual(self.blue.uom_ids, self.uom_pack_6 | self.uom_gross)
        self.assertEqual(self.green.uom_ids, self.uom_gross)
        with mute_logger("odoo.models.unlink"):
            self.template.uom_ids -= self.uom_gross
        self.assertEqual(self.red.uom_ids, self.uom_dozen)
        self.assertEqual(self.blue.uom_ids, self.uom_pack_6)
        self.assertFalse(self.green.uom_ids)

    def test_template_uom_ids_replaced(self):
        """Replacing the product's packagings keeps the extra ones.

        Scenario:
            1. Share a dozen packaging with every variant, and give a pack of 6
               to the red one.
            2. On the product, replace the packagings with the gross.
        Expected:
            - Every variant has the gross instead of the dozen, and the red one
              keeps its pack of 6.
        """
        self.template.uom_ids = self.uom_dozen
        self.red.extra_uom_ids |= self.uom_pack_6
        with mute_logger("odoo.models.unlink"):
            self.template.uom_ids = [Command.set(self.uom_gross.ids)]
        self.assertEqual(self.red.uom_ids, self.uom_pack_6 | self.uom_gross)
        for variant in self.blue | self.green:
            self.assertEqual(variant.uom_ids, self.uom_gross)

    def test_template_edit_keeps_existing_packagings(self):
        """Editing the product's packagings leaves the existing ones untouched.

        Scenario:
            1. Give a dozen packaging with a barcode to the red variant.
            2. On the product, add the gross.
        Expected:
            - The red variant keeps the same dozen packaging, with its barcode.
        """
        self.red.extra_uom_ids = self.uom_dozen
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
        self.red.extra_uom_ids = self.uom_dozen
        (self.template | chair).write({"uom_ids": [Command.link(self.uom_gross.id)]})
        self.assertEqual(self.red.uom_ids, self.uom_dozen | self.uom_gross)
        for variant in (self.blue | self.green) + chair.product_variant_ids:
            self.assertEqual(variant.uom_ids, self.uom_gross)

    def test_new_variants_keep_extra_packagings(self):
        """The variants replacing others keep their packagings.

        Scenario:
            1. Share the gross with every variant, and give a dozen packaging
               to the red variant and a pack of 6 to the blue one.
            2. Add the size attribute, which replaces the variants.
        Expected:
            - The new red variants have the gross and the dozen, the new blue
              ones the gross and the pack of 6, the new green ones the gross.
        """
        self.template.uom_ids = self.uom_gross
        self.red.extra_uom_ids |= self.uom_dozen
        self.blue.extra_uom_ids |= self.uom_pack_6
        with mute_logger("odoo.models.unlink"):
            self.template.attribute_line_ids = [
                Command.create(
                    {
                        "attribute_id": self.size_attribute.id,
                        "value_ids": [Command.set(self.size_attribute.value_ids.ids)],
                    }
                )
            ]
        extra_uoms = {"red": self.uom_dozen, "blue": self.uom_pack_6}
        for variant in self.template.product_variant_ids:
            color = variant.product_template_attribute_value_ids.filtered(
                lambda ptav: ptav.attribute_id == self.color_attribute
            )
            self.assertEqual(
                variant.uom_ids,
                self.uom_gross | extra_uoms.get(color.name, self.env["uom.uom"]),
            )

    def test_new_variant_gets_shared_packagings(self):
        """A new variant starts with the packagings shared by the product.

        Scenario:
            1. Share the gross with the chair's sizes, and give a dozen
               packaging to its size S.
            2. Add size L to the chair.
        Expected:
            - The new size L has the gross only.
        """
        chair = self._create_chair(uom_ids=[Command.set(self.uom_gross.ids)])
        size_s = chair.product_variant_ids.filtered(
            lambda v: v.product_template_attribute_value_ids.name == "S"
        )
        size_s.extra_uom_ids |= self.uom_dozen
        chair.attribute_line_ids.value_ids |= self.size_attribute_l
        size_l = chair.product_variant_ids.filtered(
            lambda v: v.product_template_attribute_value_ids.name == "L"
        )
        self.assertEqual(size_l.uom_ids, self.uom_gross)
        self.assertEqual(size_l.packaging_ids.uom_id, self.uom_gross)

    def test_available_uoms(self):
        """The available units of a variant are its unit and its packagings.

        The product offers the packagings of all its variants.
        """
        self._enable_uom()
        self.red.extra_uom_ids = self.uom_dozen
        self.assertEqual(self.red._get_available_uoms(), self.uom_unit | self.uom_dozen)
        self.assertTrue(self.red._has_multiple_uoms())
        self.assertEqual(self.blue._get_available_uoms(), self.uom_unit)
        self.assertFalse(self.blue._has_multiple_uoms())
        self.assertEqual(
            self.template._get_available_uoms(), self.uom_unit | self.uom_dozen
        )
        self.assertTrue(self.template._has_multiple_uoms())

    def test_single_variant_product(self):
        """On a single-variant product, all the packagings are the product's.

        Scenario:
            1. On a product without variants, set a dozen packaging from the
               product.
            2. Replace it with a pack of 6 from the variant.
        Expected:
            - After each step, the product and its variant show the same
              packagings, and the variant has no extra packaging.
        """
        template = self.product.product_tmpl_id
        template.uom_ids = self.uom_dozen
        self.assertEqual(self.product.uom_ids, self.uom_dozen)
        with mute_logger("odoo.models.unlink"):
            self.product.uom_ids = self.uom_pack_6
        self.assertEqual(template.uom_ids, self.uom_pack_6)
        self.assertFalse(self.product.extra_uom_ids)

    def test_create_template_with_variants_and_uom_ids(self):
        """A product created with variants and packagings shares them.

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
            1. Share a pack of 6 with every variant, and give a dozen packaging
               to the red variant.
            2. Delete the red variant.
        Expected:
            - The product only offers the pack of 6.
        """
        self.template.uom_ids = self.uom_pack_6
        self.red.extra_uom_ids |= self.uom_dozen
        with mute_logger("odoo.models.unlink"):
            self.red.unlink()
        self.assertEqual(self.template.uom_ids, self.uom_pack_6)
        self.assertEqual(
            self.template._get_available_uoms(), self.uom_unit | self.uom_pack_6
        )

    def test_archived_variant(self):
        """Archived variants keep their extra packagings, and follow the shared ones.

        Scenario:
            1. Share a pack of 6 with every variant, give a dozen packaging to
               the red variant, then archive it.
            2. On the product, replace the pack of 6 with the gross.
            3. Restore the red variant.
        Expected:
            - After step 1, the product no longer offers the dozen, even when
              read with the archived records.
            - The red variant comes back with its dozen and the gross.
        """
        self.template.uom_ids = self.uom_pack_6
        self.red.extra_uom_ids |= self.uom_dozen
        self.red.action_archive()
        for template in (self.template, self.template.with_context(active_test=False)):
            self.assertEqual(
                template._get_available_uoms(), self.uom_unit | self.uom_pack_6
            )
        with mute_logger("odoo.models.unlink"):
            self.template.uom_ids = self.uom_gross
        self.red.action_unarchive()
        self.assertEqual(self.red.uom_ids, self.uom_dozen | self.uom_gross)
        self.assertEqual(self.red.packaging_ids.uom_id, self.uom_dozen | self.uom_gross)

    def test_search_variant_uom_ids(self):
        """Variants are found by their shared and extra packagings.

        Scenario:
            1. Give a dozen packaging to the red variant only.
            2. Search the sofa variants by packaging.
            3. Share the gross with every variant, and search again.
        Expected:
            - Searching for the dozen, or for any packaging, finds the red one.
            - Searching without the dozen, or without any packaging, finds the
              blue and green ones.
            - Once shared, searching for the gross finds every variant, and
              searching without any packaging finds none.
        """
        self.red.extra_uom_ids = self.uom_dozen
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
        self.template.uom_ids = self.uom_gross
        with_gross = products.search([*sofa, ("uom_ids", "in", self.uom_gross.ids)])
        without_any = products.search([*sofa, ("uom_ids", "=", False)])
        self.assertEqual(with_gross, self.red | self.blue | self.green)
        self.assertFalse(without_any)

    def test_packaging_removed_from_archived_variant(self):
        """Archived variants count in the packagings the product shares.

        Scenario:
            1. Share a dozen packaging with every variant, then archive the red
               variant.
            2. Remove the dozen from the archived red variant.
        Expected:
            - The product no longer shares the dozen: it is an extra packaging
              of the blue and green variants.
        """
        self.template.uom_ids = self.uom_dozen
        self.red.action_archive()
        with mute_logger("odoo.models.unlink"):
            self.red.packaging_ids.unlink()
        self.assertFalse(self.template.uom_ids)
        self.assertEqual(self.blue.extra_uom_ids, self.uom_dozen)
        self.assertEqual(self.green.extra_uom_ids, self.uom_dozen)

    def test_variant_without_packaging_deleted(self):
        """Deleting the only variant without a packaging makes it shared.

        Scenario:
            1. Give a dozen packaging to the red and blue variants.
            2. Delete the green variant, which has none.
        Expected:
            - The product shares the dozen, and no variant has it as an extra
              packaging.
        """
        (self.red | self.blue).extra_uom_ids = self.uom_dozen
        self.assertFalse(self.template.uom_ids)
        with mute_logger("odoo.models.unlink"):
            self.green.unlink()
        self.assertEqual(self.template.uom_ids, self.uom_dozen)
        self.assertFalse((self.red | self.blue).extra_uom_ids)

    def test_variant_without_packaging_archived(self):
        """Archiving the only variant without a packaging does not make it shared.

        Scenario:
            1. Give a dozen packaging to the red and blue variants.
            2. Archive the green variant, which has none.
        Expected:
            - The product still shares nothing: the dozen stays an extra
              packaging of the red and blue variants.
        """
        (self.red | self.blue).extra_uom_ids = self.uom_dozen
        self.green.action_archive()
        self.assertFalse(self.template.uom_ids)
        self.assertEqual(self.red.extra_uom_ids, self.uom_dozen)

    def test_packaging_added_to_every_variant(self):
        """A packaging every variant ends up with is shared by the product.

        Scenario:
            1. Give a dozen packaging to the red and blue variants.
            2. Give it to the green variant too.
        Expected:
            - The product shares the dozen, and no variant has it as an extra
              packaging.
        """
        (self.red | self.blue).extra_uom_ids = self.uom_dozen
        self.green.extra_uom_ids = self.uom_dozen
        self.assertEqual(self.template.uom_ids, self.uom_dozen)
        self.assertFalse(self.template.product_variant_ids.extra_uom_ids)

    def test_variant_uom_ids_refused(self):
        """The packagings of a variant with siblings are not set on the variant.

        Scenario:
            1. Set the dozen as the red variant's packagings.
        Expected:
            - It is refused: they are shared with the blue and green variants.
        """
        with self.assertRaisesRegex(UserError, "shared with the other variants"):
            self.red.uom_ids = self.uom_dozen

    def test_variant_form_packagings_list(self):
        """The packagings edited in the list of the variant form are saved.

        Scenario:
            1. Share a pack of 6 with every variant.
            2. On the red variant's form, add a dozen to its packagings, and
               save.
            3. On the same form, remove its pack of 6, and save.
        Expected:
            - After step 2, the red variant has the dozen as extra packaging.
            - After step 3, the pack of 6 is no longer shared: it is an extra
              packaging of the blue and green variants.
        """
        self._enable_uom()
        self.template.uom_ids = self.uom_pack_6
        view = self.env.ref("product.product_variant_easy_edit_view")
        with Form(self.red, view=view) as form:
            with form.packaging_ids.new() as line:
                line.uom_id = self.uom_dozen
        self.assertEqual(self.red.extra_uom_ids, self.uom_dozen)
        with Form(self.red, view=view) as form, mute_logger("odoo.models.unlink"):
            form.packaging_ids.remove(index=0)
        self.assertEqual(self.red.uom_ids, self.uom_dozen)
        self.assertFalse(self.template.uom_ids)
        self.assertEqual(self.blue.extra_uom_ids, self.uom_pack_6)

    def test_variant_form_extra_packagings_while_edited(self):
        """The variant form shows its extra packagings while they are edited.

        Scenario:
            1. Share a pack of 6 with every variant, and give a dozen to the
               red one.
            2. On the red variant's form, remove its dozen, without saving.
            3. Then add a gross, without saving.
        Expected:
            - After step 2, the form shows no extra packaging.
            - After step 3, the form shows the gross only: the pack of 6 is
              still the product's.
        """
        self._enable_uom()
        self.template.uom_ids = self.uom_pack_6
        self.red.extra_uom_ids = self.uom_dozen
        view = self.env.ref("product.product_variant_easy_edit_view")
        form = Form(self.red, view=view)
        index = [p.uom_id for p in self.red.packaging_ids].index(self.uom_dozen)
        form.packaging_ids.remove(index=index)
        self.assertFalse(list(form.extra_uom_ids))
        with form.packaging_ids.new() as line:
            line.uom_id = self.uom_gross
        self.assertEqual(list(form.extra_uom_ids), list(self.uom_gross))

    def test_extra_packaging_already_shared(self):
        """An extra packaging the product already shares is not added twice.

        Scenario:
            1. Share a dozen packaging with every variant.
            2. Set the dozen as an extra packaging of the red variant.
        Expected:
            - The red variant still has a single dozen packaging, shared by
              the product, and no extra packaging.
        """
        self.template.uom_ids = self.uom_dozen
        packaging = self.red.packaging_ids
        self.red.extra_uom_ids = self.uom_dozen
        self.assertEqual(self.red.packaging_ids, packaging)
        self.assertFalse(self.red.extra_uom_ids)

    def test_template_uom_ids_cleared(self):
        """Clearing the product's packagings keeps the extra ones.

        Scenario:
            1. Share a dozen packaging with every variant, and give a pack of 6
               to the red one.
            2. On the product, clear the packagings.
        Expected:
            - No variant has the dozen anymore, and the red one keeps its pack
              of 6.
        """
        self.template.uom_ids = self.uom_dozen
        self.red.extra_uom_ids |= self.uom_pack_6
        with mute_logger("odoo.models.unlink"):
            self.template.uom_ids = False
        self.assertEqual(self.red.uom_ids, self.uom_pack_6)
        self.assertFalse((self.blue | self.green).uom_ids)

    def test_first_attribute_keeps_packagings(self):
        """The variants of a product getting its first attribute keep its packagings.

        Scenario:
            1. Give a dozen packaging to a product without variants.
            2. Add the color attribute, which replaces its variant.
        Expected:
            - Every new variant has the dozen, shared by the product.
        """
        template = self.env["product.template"].create(
            {
                "name": "Stool",
                "uom_id": self.uom_unit.id,
                "uom_ids": [Command.set(self.uom_dozen.ids)],
            }
        )
        with mute_logger("odoo.models.unlink"):
            template.attribute_line_ids = [
                Command.create(
                    {
                        "attribute_id": self.color_attribute.id,
                        "value_ids": [Command.set(self.color_attribute.value_ids.ids)],
                    }
                )
            ]
        self.assertEqual(len(template.product_variant_ids), 3)
        self.assertEqual(template.uom_ids, self.uom_dozen)
        for variant in template.product_variant_ids:
            self.assertEqual(variant.packaging_ids.uom_id, self.uom_dozen)

    def test_dynamic_variant_gets_shared_packagings(self):
        """A dynamic variant starts with the packagings its product shares.

        Scenario:
            1. A table with a dynamic size has its sizes S and M, which share a
               pack of 6, and size S also has a dozen.
            2. Create the size L variant.
        Expected:
            - Size L only has the pack of 6.
        """
        size = self.env["product.attribute"].create(
            {
                "name": "Dynamic size",
                "create_variant": "dynamic",
                "value_ids": [Command.create({"name": name}) for name in "SML"],
            }
        )
        table = self.env["product.template"].create(
            {
                "name": "Table",
                "uom_id": self.uom_unit.id,
                "attribute_line_ids": [
                    Command.create(
                        {
                            "attribute_id": size.id,
                            "value_ids": [Command.set(size.value_ids.ids)],
                        }
                    )
                ],
            }
        )
        ptav_s, ptav_m, ptav_l = table.attribute_line_ids.product_template_value_ids
        size_s = table._create_product_variant(ptav_s)
        table._create_product_variant(ptav_m)
        table.uom_ids = self.uom_pack_6
        size_s.extra_uom_ids |= self.uom_dozen
        size_l = table._create_product_variant(ptav_l)
        self.assertEqual(size_l.uom_ids, self.uom_pack_6)
        self.assertEqual(size_s.uom_ids, self.uom_pack_6 | self.uom_dozen)

    def test_create_variant_with_extra_uom_ids(self):
        """A variant created with extra packagings gets them on top of the shared ones.

        Scenario:
            1. A table with a dynamic size shares a pack of 6, and has its
               size M.
            2. Create its size S variant with a dozen as extra packaging.
        Expected:
            - Size S has the pack of 6 and the dozen, the dozen as extra
              packaging.
            - Size M only has the pack of 6.
        """
        size = self.env["product.attribute"].create(
            {
                "name": "Dynamic size",
                "create_variant": "dynamic",
                "value_ids": [Command.create({"name": name}) for name in "SM"],
            }
        )
        table = self.env["product.template"].create(
            {
                "name": "Table",
                "uom_id": self.uom_unit.id,
                "uom_ids": [Command.set(self.uom_pack_6.ids)],
                "attribute_line_ids": [
                    Command.create(
                        {
                            "attribute_id": size.id,
                            "value_ids": [Command.set(size.value_ids.ids)],
                        }
                    )
                ],
            }
        )
        ptav_s, ptav_m = table.attribute_line_ids.product_template_value_ids
        size_m = table._create_product_variant(ptav_m)
        size_s = self.env["product.product"].create(
            {
                "product_tmpl_id": table.id,
                "product_template_attribute_value_ids": [Command.set(ptav_s.ids)],
                "extra_uom_ids": [Command.set(self.uom_dozen.ids)],
            }
        )
        self.assertEqual(size_s.packaging_ids.uom_id, self.uom_pack_6 | self.uom_dozen)
        self.assertEqual(size_s.extra_uom_ids, self.uom_dozen)
        self.assertEqual(size_m.uom_ids, self.uom_pack_6)

    def test_copy_product(self):
        """A duplicated product keeps the packagings it shares.

        Scenario:
            1. Share a dozen packaging with every sofa, and give a pack of 6
               to the red one.
            2. Duplicate the sofa.
        Expected:
            - Every variant of the copy has the dozen.
        """
        self.template.uom_ids = self.uom_dozen
        self.red.extra_uom_ids |= self.uom_pack_6
        copy = self.template.copy()
        self.assertEqual(copy.uom_ids, self.uom_dozen)
        for variant in copy.product_variant_ids:
            self.assertEqual(variant.packaging_ids.uom_id, self.uom_dozen)

    def test_split_packagings(self):
        """Stale stored packagings are split again into shared and extra ones.

        This is what installing the module, or upgrading it, finds: the
        product stores the packagings of all its variants, and the variants
        no extra packagings.

        Scenario:
            1. Share a pack of 6 with every variant, and give a dozen to the
               red one.
            2. Store the dozen on the product, and no extra packaging on the
               red variant, as before the module.
            3. Split the packagings.
        Expected:
            - The product shares the pack of 6, and the red variant has the
              dozen as extra packaging.
            - The packagings stay the same records.
        """
        self.template.uom_ids = self.uom_pack_6
        self.red.extra_uom_ids = self.uom_dozen
        packagings = self.template.product_variant_ids.packaging_ids
        self.env.flush_all()
        self.env.cr.execute(
            "INSERT INTO product_template_uom_uom_rel VALUES (%s, %s)",
            (self.template.id, self.uom_dozen.id),
        )
        self.env.cr.execute(
            "DELETE FROM product_product_uom_uom_rel WHERE product_product_id = %s",
            (self.red.id,),
        )
        self.env.invalidate_all()
        self.assertEqual(self.template.uom_ids, self.uom_pack_6 | self.uom_dozen)
        split_packagings(self.env)
        self.assertEqual(self.template.uom_ids, self.uom_pack_6)
        self.assertEqual(self.red.extra_uom_ids, self.uom_dozen)
        self.assertEqual(self.template.product_variant_ids.packaging_ids, packagings)
