from pathlib import Path

from odoo.exceptions import UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestAssetDisposalFix(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Asset Test Partner"})
        cls.asset_account = cls.env["account.account"].create({
            "name": "Asset Account",
            "code": "XASSET01",
            "user_type_id": cls.env.ref("account.data_account_type_fixed_assets").id,
            "reconcile": False,
        })
        cls.expense_account = cls.env["account.account"].create({
            "name": "Asset Expense",
            "code": "XEXP001",
            "user_type_id": cls.env.ref("account.data_account_type_expenses").id,
            "reconcile": False,
        })
        cls.journal = cls.env["account.journal"].create({
            "name": "Asset Journal",
            "code": "ASF1",
            "type": "general",
        })
        cls.category = cls.env["account.asset.category"].create({
            "name": "Plan Test Category",
            "account_asset_id": cls.asset_account.id,
            "account_depreciation_id": cls.asset_account.id,
            "account_depreciation_expense_id": cls.expense_account.id,
            "journal_id": cls.journal.id,
            "method": "linear",
            "method_number": 5,
            "method_period": 12,
            "method_time": "number",
            "type": "purchase",
        })

    def _create_asset(self, name):
        asset = self.env["account.asset.asset"].create({
            "name": name,
            "code": name,
            "category_id": self.category.id,
            "value": 1000.0,
            "salvage_value": 0.0,
            "partner_id": self.partner.id,
            "date": "2026-01-01",
            "date_first_depreciation": "manual",
            "first_depreciation_manual_date": "2026-01-01",
        })
        asset.validate()
        return asset

    def _create_gain_loss_accounts(self, suffix):
        gain_account = self.env["account.account"].create({
            "name": "Gain on Asset Disposal %s" % suffix,
            "code": "XG%s" % suffix,
            "user_type_id": self.env.ref(
                "account.data_account_type_other_income"
            ).id,
            "reconcile": False,
        })
        loss_account = self.env["account.account"].create({
            "name": "Loss on Asset Disposal %s" % suffix,
            "code": "XL%s" % suffix,
            "user_type_id": self.env.ref("account.data_account_type_expenses").id,
            "reconcile": False,
        })
        return gain_account, loss_account

    def _create_reference_bill(self, suffix):
        return self.env["account.move"].create({
            "ref": "BILL-%s" % suffix,
            "partner_id": self.partner.id,
            "journal_id": self.journal.id,
            "date": "2026-02-01",
            "line_ids": [
                (0, 0, {
                    "name": "Bill %s expense" % suffix,
                    "account_id": self.expense_account.id,
                    "debit": 100.0,
                    "credit": 0.0,
                }),
                (0, 0, {
                    "name": "Bill %s balancing" % suffix,
                    "account_id": self.asset_account.id,
                    "debit": 0.0,
                    "credit": 100.0,
                }),
            ],
        })

    def _create_account_user(self, suffix):
        return self.env["res.users"].create({
            "name": "Account User %s" % suffix,
            "login": "account_user_%s" % suffix,
            "groups_id": [(6, 0, [
                self.env.ref("account.group_account_user").id,
            ])],
        })

    def test_module_loads_asset_disposal_wizard_model(self):
        wizard_model = self.env["asset.disposal.wizard"]
        self.assertEqual(wizard_model._name, "asset.disposal.wizard")

    def test_asset_exposes_disposal_metadata_fields(self):
        asset = self._create_asset("AST-SALE-FIELDS-01")
        self.assertIn("disposal_date", asset._fields)
        self.assertIn("disposal_move_id", asset._fields)
        self.assertIn("disposal_note", asset._fields)
        self.assertIn("is_disposed", asset._fields)
        self.assertNotIn("disposal_partner_id", asset._fields)
        self.assertNotIn("disposal_amount", asset._fields)
        self.assertFalse(asset.is_disposed)

    def test_asset_supports_additional_bill_references(self):
        asset = self._create_asset("AST-BILL-01")
        bill_1 = self._create_reference_bill("01")
        bill_2 = self._create_reference_bill("02")

        asset.write({
            "invoice_id": bill_1.id,
            "additional_bill_ids": [(6, 0, [bill_2.id])],
        })

        self.assertEqual(asset.invoice_id, bill_1)
        self.assertEqual(asset.additional_bill_ids, bill_2)

    def test_open_additional_bills_action_returns_account_move_action(self):
        asset = self._create_asset("AST-OPEN-ADD-01")
        bill_1 = self._create_reference_bill("31")
        bill_2 = self._create_reference_bill("32")

        asset.write({
            "additional_bill_ids": [(6, 0, [bill_1.id, bill_2.id])],
        })

        action = asset.action_open_additional_bills()
        self.assertEqual(action["type"], "ir.actions.act_url")
        self.assertEqual(action["target"], "new")
        self.assertIn("/web#", action["url"])

    def test_asset_supports_supporting_document_references(self):
        asset = self._create_asset("AST-SUPPORT-01")
        support_move = self._create_reference_bill("21")

        asset.write({
            "supporting_move_ids": [(6, 0, [support_move.id])],
        })

        self.assertIn("supporting_move_ids", asset._fields)
        self.assertEqual(asset.supporting_move_ids, support_move)

    def test_open_supporting_documents_action_returns_account_move_action(self):
        asset = self._create_asset("AST-OPEN-SUP-01")
        move = self._create_reference_bill("33")

        asset.write({
            "supporting_move_ids": [(6, 0, [move.id])],
        })

        action = asset.action_open_supporting_documents()
        self.assertEqual(action["type"], "ir.actions.act_url")
        self.assertEqual(action["target"], "new")
        self.assertIn("/web#", action["url"])

    def test_account_user_open_additional_bills_returns_readonly_url(self):
        asset = self._create_asset("AST-OPEN-ADD-RO-01")
        bill = self._create_reference_bill("34")
        user = self._create_account_user("34")

        asset.write({"additional_bill_ids": [(6, 0, [bill.id])]})

        action = asset.with_user(user).action_open_additional_bills()
        readonly_action = self.env.ref(
            "autoinfo_asset_sale_fix.action_account_move_readonly_autoinfo"
        )

        self.assertEqual(action["type"], "ir.actions.act_url")
        self.assertIn("action=%s" % readonly_action.id, action["url"])

    def test_account_user_open_supporting_documents_returns_readonly_url(self):
        asset = self._create_asset("AST-OPEN-SUP-RO-01")
        move = self._create_reference_bill("35")
        user = self._create_account_user("35")

        asset.write({"supporting_move_ids": [(6, 0, [move.id])]})

        action = asset.with_user(user).action_open_supporting_documents()
        readonly_action = self.env.ref(
            "autoinfo_asset_sale_fix.action_account_move_readonly_autoinfo"
        )

        self.assertEqual(action["type"], "ir.actions.act_url")
        self.assertIn("action=%s" % readonly_action.id, action["url"])

    def test_bill_can_open_linked_assets_popup(self):
        asset = self._create_asset("AST-POPUP-01")
        bill = self._create_reference_bill("41")
        asset.write({"invoice_id": bill.id})

        action = bill.action_open_linked_assets_popup()
        self.assertEqual(action["type"], "ir.actions.act_window")
        self.assertEqual(action["res_model"], "account.asset.asset")
        self.assertEqual(action["target"], "new")
        self.assertIsInstance(action["views"], list)
        self.assertEqual(action["views"], [(False, "form")])

    def test_bill_can_open_multiple_linked_assets_popup(self):
        asset_1 = self._create_asset("AST-POPUP-02")
        asset_2 = self._create_asset("AST-POPUP-03")
        bill = self._create_reference_bill("42")
        asset_1.write({"invoice_id": bill.id})
        asset_2.write({"additional_bill_ids": [(6, 0, [bill.id])]})

        action = bill.action_open_linked_assets_popup()
        self.assertEqual(action["type"], "ir.actions.act_window")
        self.assertEqual(action["res_model"], "account.asset.asset")
        self.assertEqual(action["target"], "new")
        self.assertIsInstance(action["views"], list)
        self.assertEqual(action["views"], [(False, "tree"), (False, "form")])

    def test_account_user_can_open_multiple_linked_assets_popup_in_readonly_mode(self):
        asset_1 = self._create_asset("AST-POPUP-04")
        asset_2 = self._create_asset("AST-POPUP-05")
        bill = self._create_reference_bill("43")
        user = self._create_account_user("43")
        readonly_tree = self.env.ref(
            "autoinfo_asset_sale_fix.view_account_asset_tree_autoinfo_readonly"
        )
        readonly_form = self.env.ref(
            "autoinfo_asset_sale_fix.view_account_asset_form_autoinfo_readonly"
        )
        asset_1.write({"invoice_id": bill.id})
        asset_2.write({"additional_bill_ids": [(6, 0, [bill.id])]})

        action = bill.with_user(user).action_open_linked_assets_popup()

        self.assertEqual(action["type"], "ir.actions.act_window")
        self.assertEqual(action["res_model"], "account.asset.asset")
        self.assertEqual(action["target"], "new")
        self.assertEqual(
            action["views"],
            [(readonly_tree.id, "tree"), (readonly_form.id, "form")],
        )
        tree_view = self.env.ref(
            "autoinfo_asset_sale_fix.view_account_asset_tree_autoinfo_readonly"
        )
        self.assertNotIn('string="Open"', tree_view.arch_db)

    def test_asset_name_get_can_show_code_and_name_by_context(self):
        asset = self._create_asset("AST-NAMEGET-01")
        name = asset.with_context(autoinfo_show_asset_code_name=1).name_get()[0][1]
        self.assertIn("AST-NAMEGET-01", name)
        self.assertIn("-", name)

    def test_asset_bill_links_fill_source_document_and_bill_can_see_asset(self):
        asset = self._create_asset("AST-BILL-LINK-01")
        bill_1 = self._create_reference_bill("11")
        bill_2 = self._create_reference_bill("12")

        asset.write({
            "invoice_id": bill_1.id,
            "additional_bill_ids": [(6, 0, [bill_2.id])],
        })

        self.assertIn("linked_asset_ids", bill_1._fields)
        self.assertIn("linked_asset_ids", bill_2._fields)
        self.assertIn(asset, bill_1.linked_asset_ids)
        self.assertIn(asset, bill_2.linked_asset_ids)

        if "invoice_origin" in bill_1._fields:
            self.assertIn(asset.code, bill_1.invoice_origin or "")
        if "invoice_origin" in bill_2._fields:
            self.assertIn(asset.code, bill_2.invoice_origin or "")

    def test_supporting_document_links_fill_source_document_and_move_can_see_asset(self):
        asset = self._create_asset("AST-SUPPORT-LINK-01")
        support_move = self._create_reference_bill("22")

        asset.write({
            "supporting_move_ids": [(6, 0, [support_move.id])],
        })

        self.assertIn("linked_asset_ids", support_move._fields)
        self.assertIn(asset, support_move.linked_asset_ids)
        self.assertIn("supporting_asset_ids", support_move._fields)
        self.assertIn(asset, support_move.supporting_asset_ids)
        if "invoice_origin" in support_move._fields:
            self.assertIn(asset.code, support_move.invoice_origin or "")

    def test_asset_rejects_duplicate_primary_bill_in_additional_bills(self):
        asset = self._create_asset("AST-BILL-02")
        bill = self._create_reference_bill("03")

        with self.assertRaises(ValidationError):
            asset.write({
                "invoice_id": bill.id,
                "additional_bill_ids": [(6, 0, [bill.id])],
            })

    def test_disposal_helpers_expose_hard_renamed_accumulated_depreciation_method(self):
        asset = self._create_asset("AST-SALE-HELPER-01")
        posted_line = asset.depreciation_line_ids[0]
        self.env["account.move"].browse(
            posted_line.create_move(post_move=False)[0]
        ).action_post()

        self.assertEqual(
            asset._get_disposal_accumulated_depreciation(), posted_line.amount
        )

    def test_disposal_helpers_expose_hard_renamed_book_value_method(self):
        asset = self._create_asset("AST-SALE-HELPER-02")
        posted_line = asset.depreciation_line_ids[0]
        self.env["account.move"].browse(
            posted_line.create_move(post_move=False)[0]
        ).action_post()

        expected = asset.value - posted_line.amount
        self.assertEqual(asset._get_disposal_book_value(), expected)

    def test_disposal_wizard_no_longer_exposes_sale_amount_or_buyer(self):
        wizard_fields = self.env["asset.disposal.wizard"]._fields
        self.assertIn("disposal_date", wizard_fields)
        self.assertNotIn("buyer_id", wizard_fields)
        self.assertNotIn("sale_amount", wizard_fields)
        self.assertNotIn("debit_account_id", wizard_fields)
        self.assertNotIn("gain_account_id", wizard_fields)
        self.assertIn("loss_account_id", wizard_fields)

    def test_disposal_wizard_rejects_already_disposed_asset(self):
        asset = self._create_asset("AST-WIZ-02")
        asset.write({"is_disposed": True})
        wizard = self.env["asset.disposal.wizard"].create({
            "asset_id": asset.id,
            "disposal_date": "2026-02-15",
            "journal_id": self.journal.id,
            "loss_account_id": self.expense_account.id,
        })
        with self.assertRaises(UserError):
            wizard.action_confirm_disposal()

    def test_disposal_wizard_requires_open_asset(self):
        asset = self._create_asset("AST-WIZ-03")
        asset.write({"state": "close"})
        wizard = self.env["asset.disposal.wizard"].create({
            "asset_id": asset.id,
            "disposal_date": "2026-02-15",
            "journal_id": self.journal.id,
            "loss_account_id": self.expense_account.id,
        })
        with self.assertRaises(UserError):
            wizard.action_confirm_disposal()

    def test_disposal_wizard_creates_only_accumulated_asset_and_loss_lines(self):
        asset = self._create_asset("AST-DISP-01")
        wizard = self.env["asset.disposal.wizard"].create({
            "asset_id": asset.id,
            "disposal_date": "2026-02-15",
            "journal_id": self.journal.id,
            "loss_account_id": self.expense_account.id,
        })
        action = wizard.action_confirm_disposal()
        move = self.env["account.move"].browse(action["res_id"])
        accounts = move.line_ids.mapped("account_id")

        self.assertEqual(action["views"], [(False, "form")])
        self.assertIn(asset.category_id.account_asset_id, accounts)
        self.assertIn(self.expense_account, accounts)
        accumulated = asset._get_disposal_accumulated_depreciation()
        if accumulated:
            self.assertIn(asset.category_id.account_depreciation_id, accounts)
        self.assertEqual(len(move.line_ids), 2 if not accumulated else 3)

    def test_cancel_disposal_notification_next_action_has_views(self):
        asset = self._create_asset("AST-CANCEL-VIEWS-01")
        wizard = self.env["asset.disposal.wizard"].create({
            "asset_id": asset.id,
            "disposal_date": "2026-02-15",
            "journal_id": self.journal.id,
            "loss_account_id": self.expense_account.id,
        })
        wizard.action_confirm_disposal()
        user = self.env["res.users"].create({
            "name": "Cancel Views User",
            "login": "cancel_views_user",
            "groups_id": [(6, 0, [
                self.env.ref("account.group_account_manager").id,
                self.env.ref(
                    "autoinfo_asset_sale_fix.group_asset_disposal_reversal"
                ).id,
            ])],
        })

        action = asset.with_user(user).action_cancel_asset_disposal()

        self.assertEqual(action["type"], "ir.actions.client")
        self.assertEqual(
            action["params"]["next"]["views"],
            [(False, "form")],
        )

    def test_disposal_wizard_skips_loss_line_when_book_value_is_zero(self):
        asset = self._create_asset("AST-DISP-02")
        for line in asset.depreciation_line_ids:
            self.env["account.move"].browse(line.create_move(post_move=False)[0]).action_post()
        wizard = self.env["asset.disposal.wizard"].create({
            "asset_id": asset.id,
            "disposal_date": "2026-12-31",
            "journal_id": self.journal.id,
            "loss_account_id": self.expense_account.id,
        })
        action = wizard.action_confirm_disposal()
        move = self.env["account.move"].browse(action["res_id"])

        self.assertEqual(len(move.line_ids), 2)
        self.assertNotIn(self.expense_account, move.line_ids.mapped("account_id"))

    def test_action_open_asset_disposal_wizard_returns_wizard_action(self):
        asset = self._create_asset("AST-SALE-ACTION-01")
        action = asset.action_open_asset_disposal_wizard()
        self.assertEqual(action["name"], "Dispose Asset")
        self.assertEqual(action["res_model"], "asset.disposal.wizard")
        self.assertEqual(action["target"], "new")
        self.assertEqual(action["views"], [(False, "form")])
        self.assertNotIn("default_buyer_id", action.get("context", {}))

    def test_disposal_wizard_form_view_is_loaded(self):
        view = self.env.ref("autoinfo_asset_sale_fix.view_asset_disposal_wizard_form")
        self.assertEqual(view.model, "asset.disposal.wizard")

    def test_asset_form_view_contains_additional_bills_field(self):
        view = self.env.ref("autoinfo_asset_sale_fix.view_account_asset_form_disposal_fix")
        self.assertIn('name="additional_bill_ids"', view.arch_db)
        self.assertIn('string="Additional Bills"', view.arch_db)

    def test_asset_form_view_contains_supporting_documents_field(self):
        view = self.env.ref("autoinfo_asset_sale_fix.view_account_asset_form_disposal_fix")
        self.assertIn('name="supporting_move_ids"', view.arch_db)
        self.assertIn('string="Supporting Documents"', view.arch_db)

    def test_asset_form_view_contains_cancel_disposal_button(self):
        view = self.env.ref("autoinfo_asset_sale_fix.view_account_asset_form_disposal_fix")
        self.assertIn('name="action_cancel_asset_disposal"', view.arch_db)
        self.assertIn('string="Cancel Disposal"', view.arch_db)

    def test_asset_form_view_uses_dispose_asset_label(self):
        view = self.env.ref("autoinfo_asset_sale_fix.view_account_asset_form_disposal_fix")
        self.assertIn('string="Dispose Asset"', view.arch_db)
        self.assertNotIn('string="Sell Asset"', view.arch_db)

    def test_asset_form_view_hides_legacy_sell_or_dispose_button(self):
        view = self.env.ref("autoinfo_asset_sale_fix.view_account_asset_form_disposal_fix")
        self.assertIn('string="Dispose Asset"', view.arch_db)
        self.assertNotIn('string="Sell or Dispose"', view.arch_db)

    def test_disposal_wizard_form_view_hides_sale_fields_for_disposal_only(self):
        view = self.env.ref("autoinfo_asset_sale_fix.view_asset_disposal_wizard_form")
        self.assertIn('name="disposal_date"', view.arch_db)
        self.assertNotIn('name="buyer_id"', view.arch_db)
        self.assertNotIn('name="sale_amount"', view.arch_db)
        self.assertNotIn('name="debit_account_id"', view.arch_db)
        self.assertNotIn('name="gain_account_id"', view.arch_db)
        self.assertIn('string="Disposal Date"', view.arch_db)

    def test_cleanup_legacy_xmlid_refs_remain_only_in_migration_layer(self):
        module_dir = Path(__file__).resolve().parents[1]
        hooks_source = (module_dir / "hooks.py").read_text(encoding="utf-8")
        migration_source = (
            module_dir / "migrations" / "15.0.1.0.1" / "pre-migrate.py"
        ).read_text(encoding="utf-8")

        self.assertIn("group_asset_sale_reversal", hooks_source)
        self.assertIn("view_asset_sale_wizard_form", hooks_source)
        self.assertIn("view_account_asset_form_sale_fix", hooks_source)
        self.assertIn("run_disposal_migration", migration_source)

    def test_asset_is_excluded_when_disposed_in_report_month(self):
        asset = self._create_asset("AST-REPORT-01")
        asset.write({
            "is_disposed": True,
            "disposal_date": "2026-02-15",
        })
        self.assertFalse(
            asset._is_visible_in_disposal_month_report("2026-02-01", "2026-02-28")
        )

    def test_filter_disposal_month_report_assets_removes_disposed_assets_from_report_month(self):
        asset_1 = self._create_asset("AST-REPORT-FILTER-01")
        asset_2 = self._create_asset("AST-REPORT-FILTER-02")
        asset_2.write({
            "is_disposed": True,
            "disposal_date": "2026-02-10",
        })

        visible_assets = (asset_1 | asset_2)._filter_disposal_month_report_assets(
            "2026-02-01", "2026-02-28"
        )

        self.assertEqual(visible_assets, asset_1)

    def test_book_value_report_parameters_exclude_disposed_assets_from_end_date(self):
        report = self.env["book.value.report"].create({
            "company_id": self.env.company.id,
            "end_date": "2026-02-28",
        })
        params = report.get_parameters()
        self.assertIn(
            "COALESCE(asset.is_disposed, false) = false OR asset.disposal_date > '2026-02-28'",
            params["p_Where"],
        )

    def test_asset_depreciation_report_parameters_exclude_assets_disposed_in_month(self):
        report = self.env["asset.depreciation.report"].create({
            "company_id": self.env.company.id,
            "rpt_month": "2",
            "rpt_year": "2026",
        })
        params = report.get_parameters()
        self.assertIn(
            "COALESCE(asset.is_disposed, false) = false OR asset.disposal_date > '2026-02-28'",
            params["p_Where"],
        )

    def test_asset_card_report_parameters_exclude_disposed_assets(self):
        report = self.env["asset.card.report"].create({})
        params = report.get_parameters()
        self.assertIn(
            "COALESCE(asset.is_disposed, false) = false",
            params["p_Where"],
        )

    def test_safe_depreciation_summary_starts_with_empty_counts(self):
        asset = self._create_asset("AST-SAFE-01")
        summary = asset._build_depreciation_run_summary()
        self.assertEqual(summary["processed_count"], 0)
        self.assertEqual(summary["success_count"], 0)
        self.assertEqual(summary["failed_count"], 0)
        self.assertEqual(summary["success_assets"], [])
        self.assertEqual(summary["failed_assets"], [])

    def test_safe_depreciation_summary_collects_failure_detail(self):
        asset = self._create_asset("AST-SAFE-02")
        summary = asset._build_depreciation_run_summary()
        asset._append_depreciation_failure_summary(
            summary,
            asset,
            "2026-02-28",
            "Lock date prevents posting",
        )
        self.assertEqual(summary["failed_count"], 1)
        self.assertEqual(summary["processed_count"], 1)
        self.assertIn("AST-SAFE-02", summary["failed_assets"][0]["asset_code"])
        self.assertIn("Lock date prevents posting", summary["failed_assets"][0]["reason"])

    def test_compute_generated_entries_safe_continues_after_single_asset_failure(self):
        good_asset = self._create_asset("AST-SAFE-RUN-OK-01")
        locked_company = self.env["res.company"].create({"name": "Locked Company 01"})
        locked_journal = self.env["account.journal"].create({
            "name": "Locked Asset Journal",
            "code": "LJ01",
            "type": "general",
            "company_id": locked_company.id,
        })
        bad_category = self.env["account.asset.category"].create({
            "name": "Bad Category",
            "account_asset_id": self.asset_account.id,
            "account_depreciation_id": self.asset_account.id,
            "account_depreciation_expense_id": self.expense_account.id,
            "journal_id": locked_journal.id,
            "company_id": locked_company.id,
            "open_asset": True,
            "method": "linear",
            "method_number": 5,
            "method_period": 12,
            "method_time": "number",
            "type": "purchase",
            "group_entries": False,
        })
        bad_asset = self.env["account.asset.asset"].create({
            "name": "AST-SAFE-RUN-BAD-01",
            "code": "AST-SAFE-RUN-BAD-01",
            "company_id": locked_company.id,
            "category_id": bad_category.id,
            "value": 1000.0,
            "salvage_value": 0.0,
            "partner_id": self.partner.id,
            "date": "2026-01-01",
            "date_first_depreciation": "manual",
            "first_depreciation_manual_date": "2026-01-01",
        })
        bad_asset.validate()

        result = self.env["account.asset.asset"].compute_generated_entries_safe("2026-02-28")
        summary = result["summary"]

        self.assertTrue(good_asset.depreciation_line_ids.filtered(lambda line: line.move_id))
        self.assertFalse(bad_asset.depreciation_line_ids.filtered(lambda line: line.move_id))
        self.assertEqual(summary["success_count"], 1)
        self.assertEqual(summary["failed_count"], 1)
        self.assertIn("AST-SAFE-RUN-BAD-01", summary["failed_assets"][0]["asset_code"])

    def test_compute_generated_entries_safe_continues_when_grouped_category_fails(self):
        ungrouped_asset = self._create_asset("AST-SAFE-RUN-UNGROUP-01")
        locked_company = self.env["res.company"].create({"name": "Locked Company 02"})
        locked_journal = self.env["account.journal"].create({
            "name": "Locked Asset Journal 02",
            "code": "LJ02",
            "type": "general",
            "company_id": locked_company.id,
        })
        grouped_category = self.env["account.asset.category"].create({
            "name": "Grouped Bad Category",
            "account_asset_id": self.asset_account.id,
            "account_depreciation_id": self.asset_account.id,
            "account_depreciation_expense_id": self.expense_account.id,
            "journal_id": locked_journal.id,
            "company_id": locked_company.id,
            "open_asset": True,
            "method": "linear",
            "method_number": 5,
            "method_period": 12,
            "method_time": "number",
            "type": "purchase",
            "group_entries": True,
        })
        grouped_asset = self.env["account.asset.asset"].create({
            "name": "AST-SAFE-RUN-GROUP-BAD-01",
            "code": "AST-SAFE-RUN-GROUP-BAD-01",
            "company_id": locked_company.id,
            "category_id": grouped_category.id,
            "value": 1000.0,
            "salvage_value": 0.0,
            "partner_id": self.partner.id,
            "date": "2026-01-01",
            "date_first_depreciation": "manual",
            "first_depreciation_manual_date": "2026-01-01",
        })
        grouped_asset.validate()

        result = self.env["account.asset.asset"].compute_generated_entries_safe("2026-02-28")
        summary = result["summary"]

        self.assertTrue(ungrouped_asset.depreciation_line_ids.filtered(lambda line: line.move_id))
        self.assertFalse(grouped_asset.depreciation_line_ids.filtered(lambda line: line.move_id))
        self.assertGreaterEqual(summary["success_count"], 1)
        self.assertGreaterEqual(summary["failed_count"], 1)

    def test_asset_depreciation_wizard_returns_notification_when_some_assets_fail(self):
        self._create_asset("AST-WIZ-SAFE-OK-01")
        locked_company = self.env["res.company"].create({"name": "Locked Company 03"})
        locked_journal = self.env["account.journal"].create({
            "name": "Locked Asset Journal 03",
            "code": "LJ03",
            "type": "general",
            "company_id": locked_company.id,
        })
        bad_category = self.env["account.asset.category"].create({
            "name": "Bad Category Wizard",
            "account_asset_id": self.asset_account.id,
            "account_depreciation_id": self.asset_account.id,
            "account_depreciation_expense_id": self.expense_account.id,
            "journal_id": locked_journal.id,
            "company_id": locked_company.id,
            "open_asset": True,
            "method": "linear",
            "method_number": 5,
            "method_period": 12,
            "method_time": "number",
            "type": "purchase",
            "group_entries": False,
        })
        bad_asset = self.env["account.asset.asset"].create({
            "name": "AST-WIZ-SAFE-BAD-01",
            "code": "AST-WIZ-SAFE-BAD-01",
            "company_id": locked_company.id,
            "category_id": bad_category.id,
            "value": 1000.0,
            "salvage_value": 0.0,
            "partner_id": self.partner.id,
            "date": "2026-01-01",
            "date_first_depreciation": "manual",
            "first_depreciation_manual_date": "2026-01-01",
        })
        bad_asset.validate()

        wizard = self.env["asset.depreciation.confirmation.wizard"].create({
            "date": "2026-02-28",
        })
        action = wizard.asset_compute()

        self.assertEqual(action["type"], "ir.actions.client")
        self.assertEqual(action["tag"], "display_notification")
        self.assertTrue(action["params"]["next"])
        self.assertEqual(
            action["params"]["next"]["views"],
            [(False, "tree"), (False, "form")],
        )
        self.assertIn("failed", action["params"]["message"].lower())

    def test_runtime_model_no_longer_owns_legacy_cleanup_init(self):
        init_filename = self.env.registry["account.asset.asset"].init.__code__.co_filename
        self.assertNotIn(
            "autoinfo_asset_sale_fix\\models\\account_asset.py",
            init_filename.replace("/", "\\"),
        )

    def test_cleanup_preserves_posted_moves_and_collects_draft_moves(self):
        asset = self._create_asset("AST-CLEANUP-01")
        posted_line = asset.depreciation_line_ids[0]
        posted_move = self.env["account.move"].browse(
            posted_line.create_move(post_move=False)[0]
        )
        posted_move.action_post()

        draft_line = asset.depreciation_line_ids.filtered(
            lambda line: not line.move_id
        )[:1]
        draft_move = self.env["account.move"].browse(
            draft_line.create_move(post_move=False)[0]
        )

        draft_moves = asset._get_asset_draft_moves_for_disposal()

        self.assertEqual(draft_moves, draft_move)
        self.assertEqual(posted_move.state, "posted")
        self.assertEqual(draft_move.state, "draft")

    def test_shared_draft_move_raises_user_error(self):
        asset_1 = self._create_asset("AST-SHARED-01")
        asset_2 = self._create_asset("AST-SHARED-02")
        line_1 = asset_1.depreciation_line_ids.filtered(lambda line: not line.move_id)[:1]
        line_2 = asset_2.depreciation_line_ids.filtered(lambda line: not line.move_id)[:1]

        shared_move = self.env["account.move"].create({
            "ref": "SHARED-DRAFT",
            "date": "2026-02-01",
            "journal_id": self.journal.id,
            "line_ids": [
                (0, 0, {
                    "name": "Shared debit",
                    "account_id": self.expense_account.id,
                    "debit": 100.0,
                    "credit": 0.0,
                }),
                (0, 0, {
                    "name": "Shared credit",
                    "account_id": self.asset_account.id,
                    "debit": 0.0,
                    "credit": 100.0,
                }),
            ],
        })
        (line_1 | line_2).write({"move_id": shared_move.id})

        with self.assertRaises(UserError):
            asset_1._cancel_and_unlink_asset_draft_moves()

    def test_set_to_close_replaces_draft_planned_move_with_new_disposal_move(self):
        asset = self._create_asset("AST-DISPOSE-01")

        posted_line = asset.depreciation_line_ids[0]
        posted_move = self.env["account.move"].browse(
            posted_line.create_move(post_move=False)[0]
        )
        posted_move.action_post()

        draft_line = asset.depreciation_line_ids.filtered(
            lambda line: not line.move_id
        )[:1]
        old_draft_move = self.env["account.move"].browse(
            draft_line.create_move(post_move=False)[0]
        )

        action = asset.set_to_close()

        new_move = self.env["account.move"].browse(action["res_id"])
        posted_moves = asset.depreciation_line_ids.mapped("move_id").filtered(
            lambda move: move.state == "posted"
        )

        self.assertEqual(old_draft_move.state, "cancel")
        self.assertEqual(action["res_model"], "account.move")
        self.assertTrue(new_move)
        self.assertEqual(new_move.state, "draft")
        self.assertNotEqual(new_move.id, old_draft_move.id)
        self.assertEqual(len(posted_moves), 1)
        self.assertEqual(posted_moves.id, posted_move.id)

    def test_set_to_close_stops_when_draft_move_is_shared(self):
        asset_1 = self._create_asset("AST-BLOCK-01")
        asset_2 = self._create_asset("AST-BLOCK-02")
        line_1 = asset_1.depreciation_line_ids.filtered(lambda line: not line.move_id)[:1]
        line_2 = asset_2.depreciation_line_ids.filtered(lambda line: not line.move_id)[:1]

        shared_move = self.env["account.move"].create({
            "ref": "SHARED-BLOCK",
            "date": "2026-03-01",
            "journal_id": self.journal.id,
            "line_ids": [
                (0, 0, {
                    "name": "Shared debit",
                    "account_id": self.expense_account.id,
                    "debit": 200.0,
                    "credit": 0.0,
                }),
                (0, 0, {
                    "name": "Shared credit",
                    "account_id": self.asset_account.id,
                    "debit": 0.0,
                    "credit": 200.0,
                }),
            ],
        })
        (line_1 | line_2).write({"move_id": shared_move.id})

        with self.assertRaises(UserError):
            asset_1.set_to_close()

        self.assertEqual(shared_move.state, "draft")
