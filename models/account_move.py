from odoo import _, fields, models
from odoo.exceptions import AccessError


class AccountMove(models.Model):
    _inherit = "account.move"

    additional_asset_ids = fields.Many2many(
        "account.asset.asset",
        "account_asset_additional_bill_rel",
        "move_id",
        "asset_id",
        string="Assets (Additional)",
        readonly=True,
    )
    supporting_asset_ids = fields.Many2many(
        "account.asset.asset",
        "account_asset_supporting_move_rel",
        "move_id",
        "asset_id",
        string="Assets (Supporting)",
        readonly=True,
    )
    linked_asset_ids = fields.Many2many(
        "account.asset.asset",
        compute="_compute_linked_asset_ids",
        string="Linked Assets",
        readonly=True,
    )

    def _compute_linked_asset_ids(self):
        for move in self:
            assets = move.asset_ids | move.additional_asset_ids | move.supporting_asset_ids
            move.linked_asset_ids = assets.sorted(lambda a: (a.code or "", a.name or "", a.id))

    def _is_system_admin(self):
        return self.env.user.has_group("base.group_system")

    def _can_view_linked_assets(self):
        return self._is_system_admin() or self.env.user.has_group(
            "account.group_account_user"
        )

    def action_open_linked_assets_popup(self):
        self.ensure_one()
        if not self._can_view_linked_assets():
            raise AccessError(_("You are not allowed to open linked assets."))
        assets = self.linked_asset_ids
        if not assets:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": _("No Assets"),
                    "message": _("No linked assets found."),
                    "sticky": False,
                    "type": "warning",
                },
            }
        if not self._is_system_admin():
            readonly_form = self.env.ref(
                "autoinfo_asset_sale_fix.view_account_asset_form_autoinfo_readonly"
            )
            readonly_tree = self.env.ref(
                "autoinfo_asset_sale_fix.view_account_asset_tree_autoinfo_readonly"
            )
            if len(assets) == 1:
                return {
                    "name": _("Asset"),
                    "type": "ir.actions.act_window",
                    "res_model": "account.asset.asset",
                    "view_mode": "form",
                    "views": [(readonly_form.id, "form")],
                    "res_id": assets.id,
                    "target": "new",
                }
            return {
                "name": _("Assets"),
                "type": "ir.actions.act_window",
                "res_model": "account.asset.asset",
                "view_mode": "tree,form",
                "views": [(readonly_tree.id, "tree"), (readonly_form.id, "form")],
                "domain": [("id", "in", assets.ids)],
                "target": "new",
                "context": {"autoinfo_show_asset_code_name": 1},
            }
        if len(assets) == 1:
            return {
                "name": _("Asset"),
                "type": "ir.actions.act_window",
                "res_model": "account.asset.asset",
                "view_mode": "form",
                "views": [(False, "form")],
                "res_id": assets.id,
                "target": "new",
            }
        return {
            "name": _("Assets"),
            "type": "ir.actions.act_window",
            "res_model": "account.asset.asset",
            "view_mode": "tree,form",
            "views": [(False, "tree"), (False, "form")],
            "domain": [("id", "in", assets.ids)],
            "target": "new",
        }
