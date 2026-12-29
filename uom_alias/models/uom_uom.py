# Copyright (C) 2025  Renato Lima - Akretion
# License LGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo import api, fields, models
from odoo.osv import expression


class Uom(models.Model):
    _inherit = "uom.uom"

    alias_ids = fields.One2many(
        comodel_name="uom.alias",
        inverse_name="uom_id",
        string="Uom Alias",
    )

    @property
    def _rec_names_search(self):
        names = super()._rec_names_search or [self._rec_name]
        return list(dict.fromkeys(names + ["alias_ids.code"]))

    @api.model
    def search(self, domain, *args, **kwargs):
        return super().search(self._domain_with_aliases(domain), *args, **kwargs)

    @api.model
    def _domain_with_aliases(self, domain):
        """Expand each ``name`` criterion with the aliases of the unit.

        The aliases are an alternative way to name the same unit, so each
        ``name`` leaf becomes ``name <op> value OR alias code <op> value``.
        Combining the aliases with the whole domain instead of with that leaf
        silently drops the other criteria of the search.
        """
        result = []
        for term in domain:
            if not (
                isinstance(term, (list, tuple)) and len(term) == 3 and term[0] == "name"
            ):
                result.append(term)
                continue
            name_term = [tuple(term)]
            alias_term = [("alias_ids.code", term[1], term[2])]
            if term[1] in expression.NEGATIVE_TERM_OPERATORS:
                # A one2many cannot express "no alias matches" in a domain
                # before Odoo 17 ("not any"), so the criterion is left as is.
                result.append(term)
                continue
            result.extend(expression.OR([name_term, alias_term]))
        return result
