import json
import logging
from urllib.parse import quote

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class AccountAssetAsset(models.Model):
    _inherit = "account.asset.asset"

    disposal_date = fields.Date(copy=False)
    disposal_move_id = fields.Many2one("account.move", copy=False)
    disposal_note = fields.Text(copy=False)
    is_disposed = fields.Boolean(default=False, copy=False)
    additional_bill_ids = fields.Many2many(
        "account.move",
        "account_asset_additional_bill_rel",
        "asset_id",
        "move_id",
        string="Additional Bills",
        copy=False,
    )
    supporting_move_ids = fields.Many2many(
        "account.move",
        "account_asset_supporting_move_rel",
        "asset_id",
        "move_id",
        string="Supporting Documents",
        copy=False,
    )

    @api.constrains("invoice_id", "additional_bill_ids")
    def _check_bill_reference_consistency(self):
        for asset in self:
            if asset.invoice_id and asset.invoice_id in asset.additional_bill_ids:
                raise ValidationError(
                    _(
                        "The primary Invoice cannot also be selected in Additional Bills."
                    )
                )

    def name_get(self):
        res = super().name_get()
        if not self.env.context.get("autoinfo_show_asset_code_name"):
            return res
        result = []
        for record in self:
            label = record.name or ""
            if record.code:
                label = "%s - %s" % (record.code, record.name or "")
            result.append((record.id, label.strip(" -")))
        return result

    def _get_bill_source_token(self):
        self.ensure_one()
        return (self.code or self.name or "").strip()

    def _append_token(self, value, token):
        if not token:
            return value
        if not value:
            return token
        parts = [p.strip() for p in value.split(",") if p.strip()]
        if token in parts:
            return value
        parts.append(token)
        return ", ".join(parts)

    def _sync_linked_bill_source_documents(self):
        for asset in self:
            token = asset._get_bill_source_token()
            if not token:
                continue
            moves = asset.invoice_id | asset.additional_bill_ids | asset.supporting_move_ids
            for move in moves:
                if "invoice_origin" not in move._fields:
                    continue
                new_origin = asset._append_token(move.invoice_origin or "", token)
                if new_origin != (move.invoice_origin or ""):
                    move.write({"invoice_origin": new_origin})

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._sync_linked_bill_source_documents()
        return records

    def write(self, vals):
        res = super().write(vals)
        if {"invoice_id", "additional_bill_ids", "supporting_move_ids"} & set(vals.keys()):
            self._sync_linked_bill_source_documents()
        return res

    def _get_web_base_url(self):
        return self.env["ir.config_parameter"].sudo().get_param("web.base.url")

    def _is_system_admin(self):
        return self.env.user.has_group("base.group_system")

    def _can_view_linked_documents(self):
        return self._is_system_admin() or self.env.user.has_group(
            "account.group_account_user"
        )

    def _ensure_can_view_linked_documents(self):
        if not self._can_view_linked_documents():
            raise UserError(_("You are not allowed to open linked documents."))

    def _get_move_readonly_action(self):
        return self.env.ref("autoinfo_asset_sale_fix.action_account_move_readonly_autoinfo")

    def _get_move_readonly_form_view(self):
        return self.env.ref("autoinfo_asset_sale_fix.view_account_move_form_autoinfo_readonly")

    def _get_asset_readonly_form_view(self):
        return self.env.ref("autoinfo_asset_sale_fix.view_account_asset_form_autoinfo_readonly")

    def _build_move_form_url(self, move, readonly=False):
        base_url = (self._get_web_base_url() or "").rstrip("/")
        if not readonly:
            return "%s/web#id=%s&model=account.move&view_type=form" % (
                base_url,
                move.id,
            )
        action = self._get_move_readonly_action()
        view = self._get_move_readonly_form_view()
        return (
            "%s/web#action=%s&id=%s&model=account.move&view_type=form&view_id=%s"
            % (base_url, action.id, move.id, view.id)
        )

    def _build_move_list_url(self, moves, readonly=False):
        base_url = (self._get_web_base_url() or "").rstrip("/")
        domain = [("id", "in", sorted(moves.ids))]
        encoded_domain = quote(json.dumps(domain))
        if not readonly:
            return "%s/web#model=account.move&view_type=list&domain=%s" % (
                base_url,
                encoded_domain,
            )
        action = self._get_move_readonly_action()
        return "%s/web#action=%s&model=account.move&view_type=list&domain=%s" % (
            base_url,
            action.id,
            encoded_domain,
        )

    def action_open_asset_form_readonly(self):
        self.ensure_one()
        self._ensure_can_view_linked_documents()
        readonly_form = self._get_asset_readonly_form_view()
        return {
            "name": _("Asset"),
            "type": "ir.actions.act_window",
            "res_model": "account.asset.asset",
            "view_mode": "form",
            "views": [(readonly_form.id, "form")],
            "res_id": self.id,
            "target": "new",
        }

    def action_open_additional_bills(self):
        self.ensure_one()
        self._ensure_can_view_linked_documents()
        moves = self.additional_bill_ids
        if not moves:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": _("No Documents"),
                    "message": _("No Additional Bills found."),
                    "sticky": False,
                    "type": "warning",
                },
            }
        if len(moves) == 1:
            return {
                "name": _("Additional Bill"),
                "type": "ir.actions.act_url",
                "target": "new",
                "url": self._build_move_form_url(
                    moves, readonly=not self._is_system_admin()
                ),
            }
        return {
            "name": _("Additional Bills"),
            "type": "ir.actions.act_url",
            "target": "new",
            "url": self._build_move_list_url(
                moves, readonly=not self._is_system_admin()
            ),
        }

    def action_open_supporting_documents(self):
        self.ensure_one()
        self._ensure_can_view_linked_documents()
        moves = self.supporting_move_ids
        if not moves:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": _("No Documents"),
                    "message": _("No Supporting Documents found."),
                    "sticky": False,
                    "type": "warning",
                },
            }
        if len(moves) == 1:
            return {
                "name": _("Supporting Document"),
                "type": "ir.actions.act_url",
                "target": "new",
                "url": self._build_move_form_url(
                    moves, readonly=not self._is_system_admin()
                ),
            }
        return {
            "name": _("Supporting Documents"),
            "type": "ir.actions.act_url",
            "target": "new",
            "url": self._build_move_list_url(
                moves, readonly=not self._is_system_admin()
            ),
        }

    def _get_disposal_posted_lines(self):
        self.ensure_one()
        return self.depreciation_line_ids.filtered(
            lambda line: line.move_id and line.move_id.state == "posted"
        )

    def _get_disposal_accumulated_depreciation(self):
        self.ensure_one()
        return sum(self._get_disposal_posted_lines().mapped("amount"))

    def _get_disposal_book_value(self):
        self.ensure_one()
        return self.value - self._get_disposal_accumulated_depreciation()

    def _prepare_asset_disposal_move_vals(
        self,
        *,
        disposal_date,
        journal,
        loss_account,
        note=None,
    ):
        self.ensure_one()
        accumulated = self._get_disposal_accumulated_depreciation()
        book_value = self._get_disposal_book_value()
        line_vals = []
        if accumulated:
            line_vals.append((0, 0, {
                "name": self.name,
                "account_id": self.category_id.account_depreciation_id.id,
                "debit": accumulated,
                "credit": 0.0,
            }))
        line_vals.append((0, 0, {
            "name": self.name,
            "account_id": self.category_id.account_asset_id.id,
            "debit": 0.0,
            "credit": self.value,
        }))
        if book_value > 0:
            line_vals.append((0, 0, {
                "name": self.name,
                "account_id": loss_account.id,
                "debit": book_value,
                "credit": 0.0,
            }))
        return {
            "ref": "%s - Asset Disposal" % (self.code or self.name),
            "date": disposal_date,
            "journal_id": journal.id,
            "line_ids": line_vals,
            "narration": note or False,
        }

    def _finalize_asset_disposal(self, *, disposal_date, move, note=None):
        self.ensure_one()
        self.write({
            "disposal_date": disposal_date,
            "disposal_move_id": move.id,
            "disposal_note": note,
            "is_disposed": True,
            "state": "close",
        })

    def _ensure_can_cancel_disposal(self):
        self.ensure_one()
        if not self.env.user.has_group(
            "autoinfo_asset_sale_fix.group_asset_disposal_reversal"
        ):
            raise UserError(_("You are not allowed to cancel an asset disposal."))

    def action_cancel_asset_disposal(self):
        self.ensure_one()
        self._ensure_can_cancel_disposal()
        if not self.is_disposed or not self.disposal_move_id:
            raise UserError(_("This asset has no disposal to cancel."))

        move = self.disposal_move_id
        if move.state == "posted":
            move.button_cancel()
        if move.state == "cancel":
            move.button_draft()
        if move.state != "draft":
            raise UserError(
                _(
                    "Cannot cancel disposal because the journal entry is not in draft state."
                )
            )
        move.unlink()

        self.write({
            "disposal_date": False,
            "disposal_move_id": False,
            "disposal_note": False,
            "is_disposed": False,
            "state": "open",
        })
        self.compute_depreciation_board()
        next_action = {
            "name": self.display_name,
            "type": "ir.actions.act_window",
            "res_model": "account.asset.asset",
            "view_mode": "form",
            "views": [(False, "form")],
            "res_id": self.id,
            "target": "current",
        }
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Disposal Cancelled"),
                "message": _("Disposal cancelled and asset restored to running state."),
                "sticky": False,
                "type": "success",
                "next": next_action,
            },
        }

    def _get_asset_draft_moves_for_disposal(self):
        self.ensure_one()
        return self.depreciation_line_ids.mapped("move_id").filtered(
            lambda move: move and move.state == "draft"
        )

    def _filter_safe_draft_moves_to_cancel(self, draft_moves):
        self.ensure_one()
        safe_moves = self.env["account.move"]
        for move in draft_moves:
            linked_asset_ids = move.asset_depreciation_ids.mapped("asset_id").ids
            if any(asset_id != self.id for asset_id in linked_asset_ids):
                raise UserError(
                    _(
                        "Cannot dispose this asset because draft journal entry %s is shared with another asset."
                    )
                    % (move.display_name,)
                )
            safe_moves |= move
        return safe_moves

    def _cancel_and_unlink_asset_draft_moves(self):
        for asset in self:
            draft_moves = asset._get_asset_draft_moves_for_disposal()
            safe_moves = asset._filter_safe_draft_moves_to_cancel(draft_moves)
            for move in safe_moves:
                if move.state != "draft":
                    continue
                move.button_cancel()
                asset_lines = move.asset_depreciation_ids.filtered(
                    lambda line: line.asset_id == asset
                )
                asset_lines.write({"move_id": False})
                asset_lines._get_move_check()

    def set_to_close(self):
        self._cancel_and_unlink_asset_draft_moves()
        return super().set_to_close()

    def action_open_asset_disposal_wizard(self):
        self.ensure_one()
        if self.is_disposed:
            raise UserError(_("This asset has already been disposed."))
        return {
            "name": _("Dispose Asset"),
            "type": "ir.actions.act_window",
            "res_model": "asset.disposal.wizard",
            "view_mode": "form",
            "views": [(False, "form")],
            "target": "new",
            "context": {
                "default_asset_id": self.id,
            },
        }

    def _is_visible_in_disposal_month_report(self, date_from, date_to):
        self.ensure_one()
        if not self.is_disposed or not self.disposal_date:
            return True
        return self.disposal_date > fields.Date.to_date(date_to)

    def _filter_disposal_month_report_assets(self, date_from, date_to):
        return self.filtered(
            lambda asset: asset._is_visible_in_disposal_month_report(
                date_from, date_to
            )
        )

    def _build_depreciation_run_summary(self):
        return {
            "processed_count": 0,
            "success_count": 0,
            "failed_count": 0,
            "success_assets": [],
            "failed_assets": [],
        }

    def _append_depreciation_success_summary(self, summary, asset, process_date):
        summary["processed_count"] += 1
        summary["success_count"] += 1
        summary["success_assets"].append({
            "asset_id": asset.id,
            "asset_code": asset.code or asset.name,
            "asset_name": asset.name,
            "process_date": str(process_date),
        })
        return summary

    def _append_depreciation_failure_summary(self, summary, asset, process_date, reason):
        summary["processed_count"] += 1
        summary["failed_count"] += 1
        summary["failed_assets"].append({
            "asset_id": asset.id,
            "asset_code": asset.code or asset.name,
            "asset_name": asset.name,
            "process_date": str(process_date),
            "reason": str(reason),
        })
        return summary

    @api.model
    def compute_generated_entries_safe(self, date, asset_type=None):
        summary = self.env["account.asset.asset"]._build_depreciation_run_summary()
        created_move_ids = []

        line_domain = [
            ("asset_id.state", "=", "open"),
            ("depreciation_date", "<=", date),
            ("move_check", "=", False),
        ]
        if asset_type:
            line_domain.append(("asset_id.type", "=", asset_type))

        due_lines = self.env["account.asset.depreciation.line"].search(line_domain)
        due_assets = due_lines.mapped("asset_id")

        ungrouped_assets = due_assets.filtered(lambda asset: not asset.category_id.group_entries)
        for asset in ungrouped_assets:
            try:
                with self.env.cr.savepoint():
                    created_ids = asset._compute_entries(date, group_entries=False)
                created_move_ids += created_ids
                self.env["account.asset.asset"]._append_depreciation_success_summary(
                    summary, asset, date
                )
            except Exception as exc:
                self.env["account.asset.asset"]._append_depreciation_failure_summary(
                    summary, asset, date, exc
                )

        grouped_assets = due_assets.filtered(lambda asset: asset.category_id.group_entries)
        for category in grouped_assets.mapped("category_id"):
            assets = grouped_assets.filtered(lambda asset: asset.category_id == category)
            if not assets:
                continue
            try:
                with self.env.cr.savepoint():
                    created_ids = assets._compute_entries(date, group_entries=True)
                created_move_ids += created_ids
                for asset in assets:
                    self.env["account.asset.asset"]._append_depreciation_success_summary(
                        summary, asset, date
                    )
            except Exception as exc:
                for asset in assets:
                    try:
                        with self.env.cr.savepoint():
                            created_ids = asset._compute_entries(date, group_entries=False)
                        created_move_ids += created_ids
                        self.env["account.asset.asset"]._append_depreciation_success_summary(
                            summary, asset, date
                        )
                    except Exception as asset_exc:
                        self.env["account.asset.asset"]._append_depreciation_failure_summary(
                            summary, asset, date, asset_exc
                        )

        return {
            "created_move_ids": created_move_ids,
            "summary": summary,
        }

    @api.model
    def _cron_generate_entries(self):
        result = self.compute_generated_entries_safe(fields.Date.context_today(self))
        summary = result["summary"]
        if summary["failed_count"]:
            reasons = "; ".join(
                "%s: %s" % (a.get("asset_code"), a.get("reason"))
                for a in summary["failed_assets"][:20]
            )
            _logger.warning(
                "Asset depreciation run finished with failures. Success=%s Failed=%s. %s",
                summary["success_count"],
                summary["failed_count"],
                reasons,
            )
        else:
            _logger.info(
                "Asset depreciation run finished successfully. Success=%s",
                summary["success_count"],
            )
        return True
