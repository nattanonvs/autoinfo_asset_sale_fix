from odoo import _, models


class AssetDepreciationConfirmationWizard(models.TransientModel):
    _inherit = "asset.depreciation.confirmation.wizard"

    def _safe_notification_text(self, text):
        return (text or "").replace("%", "%%").replace("\n", " ").strip()

    def asset_compute(self):
        self.ensure_one()
        context = self._context
        result = self.env["account.asset.asset"].compute_generated_entries_safe(
            self.date, asset_type=context.get("asset_type")
        )
        created_move_ids = result["created_move_ids"]
        summary = result["summary"]
        next_action = {
            "name": _("Created Asset Moves")
            if context.get("asset_type") == "purchase"
            else _("Created Revenue Moves"),
            "view_type": "form",
            "view_mode": "tree,form",
            "views": [(False, "tree"), (False, "form")],
            "res_model": "account.move",
            "view_id": False,
            "domain": [("id", "in", created_move_ids)],
            "type": "ir.actions.act_window",
        }
        if not summary["failed_count"]:
            return next_action

        failed_details = []
        for failed in summary["failed_assets"][:10]:
            failed_details.append(
                "%s: %s"
                % (
                    self._safe_notification_text(failed.get("asset_code")),
                    self._safe_notification_text(failed.get("reason")),
                )
            )
        message = self._safe_notification_text(
            _("Depreciation run summary. Success: %s, Failed: %s")
            % (summary["success_count"], summary["failed_count"])
        )
        if failed_details:
            message = "%s. %s %s" % (
                message,
                self._safe_notification_text(_("Failed assets:")),
                self._safe_notification_text("; ".join(failed_details)),
            )

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Depreciation Summary"),
                "message": message,
                "sticky": True,
                "type": "warning",
                "next": next_action,
            },
        }
