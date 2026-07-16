from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestAssetDisposalReversal(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Reversal Partner"})
        cls.asset_account = cls.env["account.account"].create({
            "name": "Reversal Asset Account",
            "code": "XRASSET01",
            "user_type_id": cls.env.ref("account.data_account_type_fixed_assets").id,
            "reconcile": False,
        })
        cls.expense_account = cls.env["account.account"].create({
            "name": "Reversal Expense",
            "code": "XREXP001",
            "user_type_id": cls.env.ref("account.data_account_type_expenses").id,
            "reconcile": False,
        })
        cls.journal = cls.env["account.journal"].create({
            "name": "Reversal Journal",
            "code": "AR01",
            "type": "general",
        })
        cls.category = cls.env["account.asset.category"].create({
            "name": "Reversal Category",
            "account_asset_id": cls.asset_account.id,
            "account_depreciation_id": cls.asset_account.id,
            "account_depreciation_expense_id": cls.expense_account.id,
            "journal_id": cls.journal.id,
            "method": "linear",
            "method_number": 5,
            "method_period": 12,
            "method_time": "number",
            "type": "purchase",
            "open_asset": True,
        })
        cls.gain_account = cls.env["account.account"].create({
            "name": "Reversal Gain",
            "code": "XRGAIN01",
            "user_type_id": cls.env.ref("account.data_account_type_other_income").id,
            "reconcile": False,
        })
        cls.loss_account = cls.env["account.account"].create({
            "name": "Reversal Loss",
            "code": "XRLOSS01",
            "user_type_id": cls.env.ref("account.data_account_type_expenses").id,
            "reconcile": False,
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

    def _dispose_asset_posted(self, asset):
        wizard = self.env["asset.disposal.wizard"].create({
            "asset_id": asset.id,
            "disposal_date": "2026-02-15",
            "journal_id": self.journal.id,
            "loss_account_id": self.loss_account.id,
        })
        action = wizard.action_confirm_disposal()
        move = self.env["account.move"].browse(action["res_id"])
        move.action_post()
        asset.invalidate_cache()
        return move

    def _create_reversal_user(self, login_suffix):
        return self.env["res.users"].create({
            "name": "Reversal User %s" % login_suffix,
            "login": "reversal_user_%s" % login_suffix,
            "groups_id": [(6, 0, [
                self.env.ref("account.group_account_manager").id,
                self.env.ref("autoinfo_asset_sale_fix.group_asset_disposal_reversal").id
            ])],
        })

    def test_disposal_reversal_group_uses_disposal_xmlid(self):
        group = self.env.ref("autoinfo_asset_sale_fix.group_asset_disposal_reversal")
        self.assertEqual(group.name, "Asset Disposal Reversal")

    def test_cancel_disposal_requires_group(self):
        asset = self._create_asset("AST-REV-01")
        self._dispose_asset_posted(asset)
        with self.assertRaises(UserError):
            asset.action_cancel_asset_disposal()

    def test_cancel_disposal_blocks_when_no_disposal(self):
        asset = self._create_asset("AST-REV-03")
        user = self._create_reversal_user("02")
        with self.assertRaises(UserError):
            asset.with_user(user).action_cancel_asset_disposal()

    def test_cancel_disposal_restores_asset_open_and_deletes_move(self):
        asset = self._create_asset("AST-REV-02")
        disposal_move = self._dispose_asset_posted(asset)
        user = self._create_reversal_user("01")
        asset_sudo = asset.with_user(user)

        action = asset_sudo.action_cancel_asset_disposal()

        self.assertFalse(disposal_move.exists())
        asset.invalidate_cache()
        self.assertEqual(asset.state, "open")
        self.assertFalse(asset.is_disposed)
        self.assertFalse(asset.disposal_move_id)
        self.assertFalse(asset.disposal_date)
        self.assertTrue(asset.depreciation_line_ids.filtered(lambda l: not l.move_id))
        self.assertEqual(action["type"], "ir.actions.client")
        self.assertEqual(action["tag"], "display_notification")
        self.assertTrue(action["params"]["next"])
        self.assertIn("cancel", action["params"]["message"].lower())
