This module adds company settings that control how secondary units are
presented on printed documents and portal pages:

- whether the unit price is shown for the primary unit, the secondary unit, or both;
- whether the separate **Second Qty** column is shown.

Sales and purchase documents are configured separately.

The settings are applied by the extension modules of each document type, such as
`sale_order_secondary_unit_report_config` and
`purchase_order_secondary_unit_report_config`, which are installed automatically
together with this module.
