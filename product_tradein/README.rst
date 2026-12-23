================
Product Trade-In
================

.. |badge1| image:: https://img.shields.io/badge/maturity-Beta-yellow.png
    :target: https://odoo-community.org/page/development-status
    :alt: Beta
.. |badge2| image:: https://img.shields.io/badge/licence-LGPL--3-blue.png
    :target: http://www.gnu.org/licenses/lgpl-3.0-standalone.html
    :alt: License: LGPL-3

|badge1| |badge2|

This module extends Odoo product management with trade-in eligibility flags
and condition-grade valuation pricing (Grades A, B, C, and D) with base price
and margin configuration.

**Table of contents**

.. contents::
   :local:

Key Features
============

* **Trade-In Eligibility Flag:** Adds a ``tradein_product`` (*Is Trade-In
  Product*) boolean field on ``product.template`` to mark products eligible
  for trade-in valuation.
* **Condition Grade Valuation Matrix:** Stores per-product trade-in pricing
  across condition grades (``a``, ``b``, ``c``, ``d``) with a base price,
  margin percentage, and computed offer price.
* **Bulk Grade Generation:** Provides an action on the product template to
  generate missing condition-grade valuation lines without duplicating existing
  records.

Configuration
=============

To configure a product for trade-in valuation:

1. Navigate to **Sales > Products > Products** or **Inventory > Products >
   Products**.
2. Select or create a product and enable **Is Trade-In Product**
   (``tradein_product``).
3. Open the **Trade-In** tab to configure condition grades, base prices, and
   margins (or use the action to generate default grade lines).

Usage
=====

1. Open a product marked with **Is Trade-In Product**.
2. Review or update the grade lines under the **Trade-In** tab; the offer
   price is calculated automatically from the base price and margin.

Bug Tracker
===========

Bugs are tracked on `GitHub Issues <https://github.com/OCA/product-attribute/issues>`_.
In case of trouble, please check there if your issue has already been reported.

Credits
=======

Authors
~~~~~~~

* Coder4web

Contributors
~~~~~~~~~~~~

* Coder4web

Maintainers
~~~~~~~~~~~

This module is part of the `OCA/product-attribute <https://github.com/OCA/product-attribute>`_
project on GitHub.

You are invited to contribute to this module.