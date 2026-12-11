from odoo.exceptions import AccessError
from odoo.tests import Form
from odoo.tests.common import TransactionCase


class TestProductLotSequence(TransactionCase):
    """Test product lot sequence."""

    @classmethod
    def setUpClass(self):
        super().setUpClass()
        self.product_product = self.env["product.product"]
        self.stock_production_lot = self.env["stock.lot"]
        self.receipt_type = self.env.ref("stock.picking_type_in")
        self.delivery_type = self.env.ref("stock.picking_type_out")

    def _create_picking(self, picking_type, move_vals_list):
        picking_form = Form(self.env["stock.picking"])
        picking_form.picking_type_id = picking_type
        for move_vals in move_vals_list:
            with picking_form.move_ids.new() as move_form:
                move_form.product_id = move_vals.get("product_id")
                move_form.product_uom_qty = move_vals.get("product_uom_qty", 1.0)
                move_form.product_uom = move_vals.get(
                    "product_uom", self.env.ref("uom.product_uom_unit")
                )
        picking = picking_form.save()
        picking.action_confirm()
        return picking

    def test_product_sequence(self):
        self.assertEqual(self.stock_production_lot._get_sequence_policy(), "product")
        product = self.product_product.create(
            dict(name="The bar of foo", tracking="serial")
        )
        self.assertTrue(product.lot_sequence_id)
        product.lot_sequence_id.write(
            dict(
                prefix="foo/",
                padding=5,
                number_increment=1,
                number_next_actual=1,
                suffix="/bar",
            )
        )
        next_serial = self.env["stock.lot"]._get_next_serial(self.env.company, product)
        self.assertRegex(next_serial, r"foo/\d{5}/bar")

    def test_manual_product_sequence_creation(self):
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.auto_create", "False"
        )
        product = self.product_product.create(
            {"name": "The original product", "tracking": "serial"}
        )
        # The ir.sequence isn't created with the product
        self.assertFalse(product.lot_sequence_id)
        # Nor with the copied product
        self.assertFalse(product.copy().lot_sequence_id)
        product.write({"name": "The renamed product"})
        self.assertFalse(product.lot_sequence_id)
        # Sequence creation is prevented for non product managers
        user = self.env["res.users"].create(
            {
                "name": "No Product Creation",
                "login": "no_product_creation",
                "group_ids": [(6, 0, [self.env.ref("base.group_user").id])],
            }
        )
        with self.assertRaises(AccessError):
            product.with_user(user).create_lot_sequence()
        # Manual creation with admin
        product.create_lot_sequence()
        self.assertEqual(product.lot_sequence_id.name, product.name)
        sequence = product.lot_sequence_id
        product.create_lot_sequence()
        self.assertEqual(product.lot_sequence_id, sequence)

    def test_manual_template_sequence_creation(self):
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.auto_create", "False"
        )
        template = self.env["product.template"].create(
            {"name": "The template product", "tracking": "lot"}
        )
        self.assertFalse(template.lot_sequence_id)
        template.create_lot_sequence()
        self.assertEqual(template.lot_sequence_id.name, template.name)
        self.assertEqual(
            template.product_variant_id.lot_sequence_id, template.lot_sequence_id
        )

    def test_lot_onchange_product_id(self):
        self.assertEqual(self.stock_production_lot._get_sequence_policy(), "product")
        product = self.product_product.create(dict(name="Shiba plush", tracking="lot"))
        self.assertTrue(product.lot_sequence_id)
        product.lot_sequence_id.write(
            dict(prefix="shiba/", padding=4, number_increment=1, number_next_actual=1)
        )
        lot_form = Form(
            self.stock_production_lot.with_company(company=self.env.company.id)
        )
        lot_form.product_id = product
        lot = lot_form.save()
        self.assertRegex(lot.name, r"shiba/\d{4}$")

    def test_global_sequence(self):
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.policy", "global"
        )
        product_1 = self.product_product.create(
            {"name": "Test global 1", "tracking": "serial"}
        )
        self.assertFalse(product_1.lot_sequence_id)
        product_2 = self.product_product.create(
            {"name": "Test global 2", "tracking": "lot"}
        )
        self.assertFalse(product_2.lot_sequence_id)
        seq = self.env["ir.sequence"].search([("code", "=", "stock.lot.serial")])
        next_sequence_number = seq.get_next_char(seq.number_next_actual)
        next_serial = self.env["stock.lot"]._get_next_serial(
            self.env.company, product_1
        )
        self.assertEqual(next_serial, next_sequence_number)
        seq._get_number_next_actual()
        next_sequence_number_2 = seq.get_next_char(seq.number_next_actual)
        next_serial_2 = self.env["stock.lot"]._get_next_serial(
            self.env.company, product_2
        )
        self.assertEqual(next_serial_2, next_sequence_number_2)

    def test_lot_onchange_product_id_global(self):
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.policy", "global"
        )
        product = self.product_product.create(
            {"name": "Test global", "tracking": "serial"}
        )
        self.assertFalse(product.lot_sequence_id)
        seq = self.env["ir.sequence"].search([("code", "=", "stock.lot.serial")])
        next_sequence_number = seq.get_next_char(seq.number_next_actual)
        lot_form = Form(self.stock_production_lot)
        self.assertEqual(lot_form.name, next_sequence_number)
        lot_form.product_id = product
        lot = lot_form.save()
        self.assertEqual(lot.name, next_sequence_number)

    def test_open_detailed_operations(self):
        # Required for `product_uom` to be visible in the view
        self.env.user.group_ids += self.env.ref("uom.group_uom")

        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.policy", "global"
        )
        seq = self.env["ir.sequence"].search([("code", "=", "stock.lot.serial")])
        first_next_sequence_number = seq.get_next_char(seq.number_next_actual)
        product = self.product_product.create(
            {"name": "Test global", "tracking": "serial"}
        )
        delivery_picking = self._create_picking(
            self.delivery_type, [{"product_id": product}]
        )
        delivery_move = delivery_picking.move_ids
        self.assertFalse(delivery_move.next_serial)
        delivery_move.action_show_details()
        self.assertFalse(delivery_move.next_serial)
        self.assertEqual(
            seq.get_next_char(seq.number_next_actual), first_next_sequence_number
        )
        receipt_picking = self._create_picking(
            self.receipt_type, [{"product_id": product}]
        )
        receipt_move = receipt_picking.move_ids
        self.assertFalse(receipt_move.next_serial)
        receipt_move.action_show_details()
        self.assertEqual(receipt_move.next_serial, first_next_sequence_number)
        new_next_sequence_number = seq.get_next_char(seq.number_next_actual)
        self.assertNotEqual(new_next_sequence_number, first_next_sequence_number)
        receipt_move.action_show_details()
        self.assertEqual(
            new_next_sequence_number, seq.get_next_char(seq.number_next_actual)
        )

    def test_create_lot_uses_product_sequence_when_name_missing(self):
        product = self.product_product.create(
            {
                "name": "Product sequence",
                "tracking": "serial",
            }
        )
        seq = product.lot_sequence_id
        seq.write(
            {
                "prefix": "test/",
                "padding": 4,
                "number_increment": 1,
                "number_next_actual": 1,
            }
        )

        expected_name = seq.get_next_char(seq.number_next_actual)
        lot = self.stock_production_lot.create(
            {
                "product_id": product.id,
            }
        )

        self.assertEqual(lot.name, expected_name)

    def test_write_lot_name_increments_product_sequence_preview(self):
        """
        - check sequence don't change on manual lot name
        - check sequence increment when used as name on write
        """
        product = self.product_product.create(
            {
                "name": "Product sequence",
                "tracking": "serial",
            }
        )
        seq = product.lot_sequence_id
        seq.write(
            {
                "prefix": "test/",
                "padding": 4,
                "number_increment": 1,
                "number_next_actual": 1,
            }
        )

        # check sequence don't change on manual name
        seq._get_number_next_actual()
        actual_number = seq.number_next_actual

        lot = self.stock_production_lot.create(
            {
                "name": "Manual lot",
                "product_id": product.id,
            }
        )
        self.assertEqual(lot.name, "Manual lot")

        seq._get_number_next_actual()
        self.assertEqual(actual_number, seq.number_next_actual)
        # / check sequence don't change on manual name

        # check sequence change on using next sequence as name
        preview_name = self.stock_production_lot._get_sequence_preview(seq)
        lot.write({"name": preview_name})

        self.assertEqual(lot.name, preview_name)

        seq._get_number_next_actual()
        self.assertNotEqual(
            seq.get_next_char(seq.number_next_actual),
            preview_name,
        )
        # / check sequence change on using next sequence as name

    def test_create_lot_with_preview_name_and_description_increments_sequence(self):
        """
        - check fetching preview sequence don't increment sequence
        - check sequence increment when used as name on create
        """
        product = self.product_product.create(
            {
                "name": "Product sequence",
                "tracking": "serial",
            }
        )
        seq = product.lot_sequence_id
        seq.write(
            {
                "prefix": "test/",
                "padding": 4,
                "number_increment": 1,
                "number_next_actual": 1,
            }
        )

        seq._get_number_next_actual()
        actual_number = seq.number_next_actual
        next_number = actual_number + seq.number_increment
        actual_name = seq.get_next_char(seq.number_next_actual)

        expected_name = self.stock_production_lot._get_sequence_preview(seq)
        preview_name = self.stock_production_lot._get_sequence_preview(seq)

        lot = self.stock_production_lot.create(
            {
                "name": f"{preview_name} - test description",
                "product_id": product.id,
            }
        )

        seq._get_number_next_actual()
        self.assertNotEqual(actual_number, seq.number_next_actual)
        self.assertEqual(next_number, seq.number_next_actual)

        next_name = seq.get_next_char(seq.number_next_actual)

        self.assertNotEqual(next_name, actual_name)
        self.assertEqual(preview_name, actual_name)
        self.assertEqual(lot.name, f"{expected_name} - test description")
        self.assertEqual(lot.name, f"{preview_name} - test description")
        self.assertEqual(seq.number_next_actual, next_number)

    def test_force_next_serial_from_context(self):
        product = self.product_product.create(
            {
                "name": "Product sequence",
                "tracking": "serial",
            }
        )
        expected = "FORCED-SERIAL"

        result = self.stock_production_lot.with_context(
            force_next_serial=expected
        )._get_next_serial(self.env.company, product)

        self.assertEqual(result, expected)

    def test_lot_sequence_number_next_compute_and_inverse(self):
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.policy", "product"
        )
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.auto_create", "True"
        )
        template = self.env["product.template"].create(
            {
                "name": "Sequence next number",
                "tracking": "serial",
            }
        )
        sequence = template.lot_sequence_id
        sequence.write(
            {
                "prefix": "next/",
                "padding": 4,
                "number_increment": 1,
                "number_next_actual": 1,
            }
        )
        template.invalidate_recordset(["lot_sequence_number_next"])
        self.assertEqual(template.lot_sequence_number_next, 1)

        # Writing the next number must update the underlying sequence
        template.write({"lot_sequence_number_next": 7})
        sequence._get_number_next_actual()
        self.assertEqual(sequence.number_next_actual, 7)

        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.auto_create", "False"
        )
        template_without_sequence = self.env["product.template"].create(
            {
                "name": "No sequence next number",
                "tracking": "serial",
            }
        )
        self.assertFalse(template_without_sequence.lot_sequence_id)
        self.assertEqual(template_without_sequence.lot_sequence_number_next, 1)
        # Writing it without a sequence must be a no-op
        template_without_sequence.write({"lot_sequence_number_next": 3})
        self.assertFalse(template_without_sequence.lot_sequence_id)

    def test_lot_sequence_created_when_enabling_tracking(self):
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.policy", "product"
        )
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.auto_create", "True"
        )
        template = self.env["product.template"].create(
            {
                "name": "Tracked later",
                "tracking": "none",
            }
        )
        self.assertFalse(template.lot_sequence_id)
        self.assertFalse(template.display_lot_sequence_fields)

        template.write({"tracking": "serial"})
        self.assertTrue(template.lot_sequence_id)
        self.assertTrue(template.display_lot_sequence_fields)

    def test_lot_sequence_explicit_on_create_and_write(self):
        sequence = self.env["ir.sequence"].create(
            {
                "name": "Explicit lot sequence",
                "prefix": "explicit/",
                "padding": 3,
                "number_increment": 1,
                "number_next": 1,
            }
        )
        template = self.env["product.template"].create(
            {
                "name": "Explicit sequence on create",
                "tracking": "serial",
                "lot_sequence_id": sequence.id,
            }
        )
        self.assertEqual(template.lot_sequence_id, sequence)
        self.assertEqual(template.lot_sequence_prefix, "explicit/")
        self.assertEqual(template.lot_sequence_padding, 3)

        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.auto_create", "False"
        )
        template_without_sequence = self.env["product.template"].create(
            {
                "name": "Explicit sequence on write",
                "tracking": "serial",
            }
        )
        self.assertFalse(template_without_sequence.lot_sequence_id)
        template_without_sequence.write({"lot_sequence_id": sequence.id})
        self.assertEqual(template_without_sequence.lot_sequence_id, sequence)
        self.assertEqual(template_without_sequence.lot_sequence_prefix, "explicit/")
        self.assertEqual(template_without_sequence.lot_sequence_padding, 3)

    def test_lot_sequence_custom_prefix_padding_and_next_number(self):
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.policy", "product"
        )
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.auto_create", "True"
        )
        template = self.env["product.template"].create(
            {
                "name": "Custom sequence fields",
                "tracking": "serial",
                "lot_sequence_prefix": "custom/",
                "lot_sequence_padding": 3,
                "lot_sequence_number_next": 9,
            }
        )
        sequence = template.lot_sequence_id
        self.assertTrue(sequence)
        self.assertEqual(sequence.prefix, "custom/")
        self.assertEqual(sequence.padding, 3)
        sequence._get_number_next_actual()
        self.assertEqual(sequence.number_next_actual, 9)

    def test_product_sequence_policy_uses_product_sequence(self):
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.policy", "product"
        )
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.auto_create", "True"
        )
        # With the product policy the default lot name is left empty
        self.assertEqual(self.stock_production_lot._default_name(), "")
        product = self.product_product.create(
            {
                "name": "Product sequence",
                "tracking": "serial",
            }
        )
        self.assertTrue(product.display_lot_sequence_fields)
        sequence = product.lot_sequence_id
        sequence.write(
            {
                "prefix": "test/",
                "padding": 4,
                "number_increment": 1,
                "number_next_actual": 1,
            }
        )

        expected = sequence.get_next_char(sequence.number_next_actual)

        result = self.stock_production_lot._get_next_serial(
            self.env.company,
            product,
        )

        self.assertEqual(result, expected)
        sequence._get_number_next_actual()
        self.assertNotEqual(
            sequence.get_next_char(sequence.number_next_actual),
            expected,
        )

    def test_global_sequence_policy_uses_global_sequence(self):
        self.env["ir.config_parameter"].set_param(
            "product_lot_sequence.policy", "global"
        )
        product = self.product_product.create(
            {
                "name": "Product sequence",
                "tracking": "serial",
            }
        )
        self.assertFalse(product.lot_sequence_id)
        self.assertFalse(product.display_lot_sequence_fields)
        sequence = self.env["ir.sequence"].search(
            [("code", "=", "stock.lot.serial")],
            limit=1,
        )
        self.assertTrue(sequence, "Global sequence shall exist.")

        sequence.write(
            {
                "prefix": "global/",
                "padding": 4,
                "number_increment": 1,
                "number_next_actual": 1,
            }
        )

        expected = sequence.get_next_char(sequence.number_next_actual)
        self.assertEqual(self.stock_production_lot._default_name(), expected)
        sequence._get_number_next_actual()
        expected = sequence.get_next_char(sequence.number_next_actual)
        result = self.stock_production_lot._get_next_serial(
            self.env.company,
            product,
        )

        self.assertEqual(result, expected)
        sequence._get_number_next_actual()
        self.assertNotEqual(
            sequence.get_next_char(sequence.number_next_actual),
            expected,
        )
