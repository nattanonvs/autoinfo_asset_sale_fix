from odoo import _, fields, models
from odoo.exceptions import UserError


class AssetDisposalWizard(models.TransientModel):
    _name = "asset.disposal.wizard"
    _description = "Asset Disposal Wizard"

    asset_id = fields.Many2one("account.asset.asset", required=True)
    disposal_date = fields.Date(required=True, default=fields.Date.context_today)
    journal_id = fields.Many2one("account.journal", required=True)
    loss_account_id = fields.Many2one("account.account", required=True)
    note = fields.Text()
    currency_id = fields.Many2one(
        "res.currency",
        related="asset_id.currency_id",
        readonly=True,
    )

    def _validate_disposal_inputs(self):
        self.ensure_one()
        if self.asset_id.is_disposed:
            raise UserError(_("This asset has already been disposed."))
        if self.asset_id.state != "open":
            raise UserError(_("Only running assets can be disposed."))

    def action_confirm_disposal(self):
        self.ensure_one()
        self._validate_disposal_inputs()
        asset = self.asset_id
        asset._cancel_and_unlink_asset_draft_moves()
        move_vals = asset._prepare_asset_disposal_move_vals(
            disposal_date=self.disposal_date,
            journal=self.journal_id,
            loss_account=self.loss_account_id,
            note=self.note,
        )
        move = self.env["account.move"].create(move_vals)
        asset._finalize_asset_disposal(
            disposal_date=self.disposal_date,
            move=move,
            note=self.note,
        )
        return {
            "name": _("Asset Disposal Journal Entry"),
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "view_mode": "form",
            "views": [(False, "form")],
            "res_id": move.id,
            "target": "current",
        }
