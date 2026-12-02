# Copyright 2021 Tecnativa - Sergio Teruel
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import api, fields, models
from odoo.tools.float_utils import float_compare, float_round


class ProductSecondaryUnitMixin(models.AbstractModel):
    """
    Mixin model that allows to compute a field from a secondary unit helper
    An example is to extend any model in which you want to compute quantities
    based on secondary units. You must add a dictionary `_secondary_unit_fields`
    as class variable with the following content:
    _secondary_unit_fields = {
        "qty_field": "product_uom_qty",
        "uom_field": "product_uom"
    }

    To compute ``qty_field`` on target model, you must convert the field to computed
    writable (computed, stored and readonly=False), and you have to define the
    compute method adding ``secondary_uom_id`` and ``secondary_uom_qty`` fields
    as dependencies and calling inside to ``self._compute_helper_target_field_qty()``.

    To compute secondary units when user changes the uom field on target model,
    you must add an onchange method on uom field and call to
    ``self._onchange_helper_product_uom_for_secondary()``

    The reverse direction (recomputing ``qty_field`` when the user picks
    ``secondary_uom_id`` in an onchange session, e.g. on a form with no sale
    order behind it) is handled automatically by this mixin's own
    ``_onchange_secondary_uom_id_for_qty()`` below - no per-model onchange
    needed for that one.

    You can see an example in ``purchase_order_secondary_unit`` on purchase-workflow
    repository.
    """

    _name = "product.secondary.unit.mixin"
    _description = "Product Secondary Unit Mixin"
    _secondary_unit_fields = {}
    _product_uom_field = "uom_id"

    @api.model
    def _get_default_secondary_uom(self):
        return self.env["product.template"]._get_default_secondary_uom()

    secondary_uom_qty = fields.Float(
        string="Secondary Qty",
        digits="Product Unit of Measure",
        store=True,
        readonly=False,
        compute="_compute_secondary_uom_qty",
        precompute=True,
    )
    secondary_uom_id = fields.Many2one(
        comodel_name="product.secondary.unit",
        string="Second unit",
        ondelete="restrict",
        default=_get_default_secondary_uom,
    )

    def _get_uom_line(self):
        return self[self._secondary_unit_fields["uom_field"]]

    def _get_product_uom(self):
        """Return the UoM the secondary unit factor refers to.

        Models where ``product_id`` is optional (a bill of materials defined at
        template level, for instance) can override this to fall back on the
        product template.
        """
        self.ensure_one()
        return self.product_id[self._product_uom_field]

    # TODO: This method is now not used in this module. Deprecate it in future.
    def _get_factor_line(self):
        uom_line = self._get_uom_line()
        return self.secondary_uom_id.factor * (
            uom_line.factor
            if self.product_id[self._product_uom_field] != uom_line
            else 1.0
        )

    def _get_quantity_from_line(self):
        return self[self._secondary_unit_fields["qty_field"]]

    @api.model
    def _get_secondary_uom_qty_depends(self):
        if not self._secondary_unit_fields:
            return []
        return [self._secondary_unit_fields["qty_field"]]

    @api.model
    def _convert_qty_to_secondary_uom(self, qty):
        # Intended to be called from other operations if needed.
        self.ensure_one()
        uom_line = self._get_uom_line()
        uom_product = self._get_product_uom()
        if uom_line != uom_product:
            qty = uom_line._compute_quantity(qty, uom_product)
        return float_round(
            qty / (self.secondary_uom_id.factor or 1.0),
            precision_rounding=self.secondary_uom_id.uom_id.rounding,
        )

    @api.depends(lambda x: x._get_secondary_uom_qty_depends())
    def _compute_secondary_uom_qty(self):
        converted_lines = self.browse()
        for line in self:
            if not line.secondary_uom_id:
                line.secondary_uom_qty = 0.0
                continue
            elif line.secondary_uom_id.dependency_type in (
                "independent",
                "secondary_priority",
            ):
                continue
            qty_line = line._get_quantity_from_line()
            line.secondary_uom_qty = line._convert_qty_to_secondary_uom(qty_line)
            converted_lines |= line
        # Only suppress the reverse computation after converting the primary
        # quantity. Other lines may still need it, e.g. after changing packaging.
        if converted_lines:
            self.env.remove_to_compute(
                field=self._fields[self._secondary_unit_fields["qty_field"]],
                records=converted_lines,
            )

    def _get_default_value_for_qty_field(self):
        return self.default_get([self._secondary_unit_fields["qty_field"]]).get(
            self._secondary_unit_fields["qty_field"]
        )

    def _compute_helper_target_field_qty(self):
        """Set the target qty field defined in model"""
        default_qty_field_value = self._get_default_value_for_qty_field()
        for rec in self:
            if not rec.secondary_uom_id:
                rec[rec._secondary_unit_fields["qty_field"]] = (
                    rec[rec._secondary_unit_fields["qty_field"]]
                    or default_qty_field_value
                )
                continue
            if rec.secondary_uom_id.dependency_type == "independent":
                if rec[rec._secondary_unit_fields["qty_field"]] == 0.0:
                    rec[rec._secondary_unit_fields["qty_field"]] = (
                        default_qty_field_value
                    )
                continue
            # "dependent" and "secondary_priority" both compute the target
            # field from the secondary qty here - they only differ in
            # _compute_secondary_uom_qty()/_onchange_helper_product_uom_for_
            # secondary() above, which "secondary_priority" skips like
            # "independent" so the secondary unit is never itself derived
            # back from the target field.
            # To avoid recompute secondary_uom_qty field when
            # secondary_uom_id changes.
            rec.env.remove_to_compute(
                field=rec._fields["secondary_uom_qty"], records=rec
            )
            qty_base = rec.secondary_uom_qty * rec.secondary_uom_id.factor
            uom_line = rec._get_uom_line()
            uom_product = rec._get_product_uom()
            qty_line = uom_product._compute_quantity(qty_base, uom_line)
            rec[rec._secondary_unit_fields["qty_field"]] = qty_line

    def _onchange_helper_product_uom_for_secondary(self):
        """Helper method to be called from onchange method of uom field in
        target model.
        """
        if not self.secondary_uom_id:
            self.secondary_uom_qty = 0.0
            return
        elif self.secondary_uom_id.dependency_type in (
            "independent",
            "secondary_priority",
        ):
            return
        qty_line = self._get_quantity_from_line()
        self.secondary_uom_qty = self._convert_qty_to_secondary_uom(qty_line)

    @api.onchange("secondary_uom_id")
    def _onchange_secondary_uom_id_for_qty(self):
        # When the secondary unit is picked *after* the secondary quantity
        # (the natural tab order on a manually-built record with no other
        # onchange behind it), the @api.depends-driven recompute of the
        # target qty field is silently skipped: the client's onchange
        # payload still carries the stale qty_field value it got back from
        # the first call (made while secondary_uom_id was still empty), and
        # being readonly=False the compute engine treats that as a
        # user-provided value and protects it from being overwritten. An
        # explicit onchange assignment isn't subject to that protection.
        # Changing the unit queues a recompute of the quantity from the secondary
        # qty, which would zero the quantity while the secondary qty is still 0.
        qty_field = self._secondary_unit_fields["qty_field"]
        for fname in (qty_field, "secondary_uom_qty"):
            self.env.remove_to_compute(self._fields[fname], self)
        if self[qty_field] and not self.secondary_uom_qty:
            self._compute_secondary_uom_qty()
        else:
            self._compute_helper_target_field_qty()

    def _is_secondary_qty_derived(self, vals):
        # The form sends the secondary qty it derived, not the unchanged quantity.
        self.ensure_one()
        if "secondary_uom_qty" not in vals:
            return True
        # The quantity is still in the previous product's unit of measure.
        if {"product_id", self._secondary_unit_fields["uom_field"]} & vals.keys():
            return False
        unit = self.env["product.secondary.unit"].browse(vals["secondary_uom_id"])
        qty_field = self._secondary_unit_fields["qty_field"]
        # Only dependent units have their secondary qty derived.
        return unit.dependency_type == "dependent" and not float_compare(
            unit._get_secondary_qty(
                self[qty_field], self._get_uom_line(), self._product_uom_field
            ),
            vals["secondary_uom_qty"],
            precision_rounding=unit.uom_id.rounding,
        )

    def write(self, vals):
        qty_field = self._secondary_unit_fields.get("qty_field")
        if not qty_field or "secondary_uom_id" not in vals or qty_field in vals:
            return super().write(vals)
        to_keep = self.filtered(
            lambda r: r[qty_field]
            and not r.secondary_uom_qty
            and r._is_secondary_qty_derived(vals)
        )
        with self.env.protecting([self._fields[qty_field]], to_keep):
            res = super().write(vals)
        if "secondary_uom_qty" not in vals:
            self.env.add_to_compute(self._fields["secondary_uom_qty"], to_keep)
        return res

    @api.model
    def default_get(self, fields_list):
        defaults = super().default_get(fields_list)
        if self.secondary_uom_id and not self.env.context.get(
            "skip_default_secondary_uom_qty", False
        ):
            defaults["secondary_uom_qty"] = 1.0
        return defaults

    def _get_secondary_uom_report_type(self):
        """Return 'sale', 'purchase', or None."""
        self.ensure_one()
        if self._name == "sale.order.line" or (
            self._name == "account.move.line"
            and self.move_id.is_sale_document(include_receipts=True)
        ):
            return "sale"
        if self._name == "purchase.order.line" or (
            self._name == "account.move.line"
            and self.move_id.is_purchase_document(include_receipts=True)
        ):
            return "purchase"
        return None

    def _get_secondary_uom_hide_col(self):
        """Return whether secondary UoM column should be hidden on reports."""
        self.ensure_one()
        if not self.secondary_uom_id:
            return True
        report_type = self._get_secondary_uom_report_type()
        if report_type == "purchase":
            return self.company_id.hide_secondary_uom_column_purchase
        if report_type == "sale":
            return self.company_id.hide_secondary_uom_column_sale
        return True

    def get_secondary_uom_display_mode(self):
        """Return display mode for secondary UoM price on reports."""
        self.ensure_one()
        if not self.secondary_uom_id:
            return "primary"
        report_type = self._get_secondary_uom_report_type()
        if report_type == "purchase":
            return self.company_id.secondary_uom_price_display_purchase
        if report_type == "sale":
            return self.company_id.secondary_uom_price_display_sale
        return "primary"

    def report_show_price_uom(self, uom_source=None):
        """Return True if UoM should be shown in price column.

        UoM is shown when the line displays multiple UoMs.
        """
        self.ensure_one()
        if not self.secondary_uom_id:
            return False
        hide_col = self._get_secondary_uom_hide_col()
        display_mode = self.get_secondary_uom_display_mode()
        if uom_source == "primary_uom" and display_mode == "secondary":
            return False
        return not hide_col or display_mode == "both"
