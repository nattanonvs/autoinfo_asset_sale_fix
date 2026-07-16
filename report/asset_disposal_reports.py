from calendar import monthrange

from odoo import fields, models
from odoo.exceptions import ValidationError

MONTH_LIST = {
    "01": "มกราคม",
    "02": "กุมภาพันธ์",
    "03": "มีนาคม",
    "04": "เมษายน",
    "05": "พฤษภาคม",
    "06": "มิถุนายน",
    "07": "กรกฎาคม",
    "08": "สิงหาคม",
    "09": "กันยายน",
    "10": "ตุลาคม",
    "11": "พฤศจิกายน",
    "12": "ธันวาคม",
}

MONTH_LIST_EN = {
    "01": "January",
    "02": "Febuary",
    "03": "March",
    "04": "April",
    "05": "May",
    "06": "June",
    "07": "July",
    "08": "August",
    "09": "September",
    "10": "October",
    "11": "November",
    "12": "December",
}


class BookValueReport(models.TransientModel):
    _inherit = "book.value.report"

    def get_parameters(self):
        rpt = self.env.ref("dtr_fixed_assets_report.r_fa_004")
        months = self.p_language == "english" and MONTH_LIST_EN or MONTH_LIST
        rpt_month = months.get(self.end_date.strftime("%m"))
        p_asset_category = "All" if self.p_language == "english" else "ทั้งหมด"
        if self.p_language == "english":
            p_header = "Book Value Report At {0} {1} {2}".format(
                self.end_date.day,
                rpt_month,
                self.end_date.strftime("%Y"),
            )
        else:
            p_header = "รายงานมูลค่าสินทรพย์ปัจจุบัน ณ วันที่ {0} {1} {2}".format(
                self.end_date.day,
                rpt_month,
                int(self.end_date.strftime("%Y")) + 543,
            )
        p_where = "WHERE asset.state != 'draft' and asset.company_id = {0}".format(
            self.company_id.id
        )
        if self.category_ids:
            p_where += "and cat.id in ({0})".format(
                ", ".join([str(i) for i in self.category_ids.ids])
            )
            p_asset_category = ", ".join(self.category_ids.mapped("name"))
        if rpt and not rpt.allow:
            self.err_msg = "Unallow Report"
            raise ValidationError("Unallow Report")
        p_where += (
            " AND (COALESCE(asset.is_disposed, false) = false"
            " OR asset.disposal_date > '%s')"
        ) % self.end_date
        return {
            "p_Print_By": self.env.user.name,
            "p_Where": p_where,
            "p_DateFormat": str(rpt.date_format),
            "p_language": str(self.p_language),
            "p_locale": "th" if rpt.date_type == "BE" else "en",
            "p_HeaderName": p_header,
            "p_Asset_Category": p_asset_category,
            "p_AtDate": str(self.end_date),
        }


class AssetDepreciationReport(models.TransientModel):
    _inherit = "asset.depreciation.report"

    def get_parameters(self):
        params = super().get_parameters()
        last_day = monthrange(int(self.rpt_year), int(self.rpt_month))[1]
        end_date = fields.Date.to_date(
            "%s-%02d-%02d" % (self.rpt_year, int(self.rpt_month), last_day)
        )
        params["p_Where"] += (
            " AND (COALESCE(asset.is_disposed, false) = false"
            " OR asset.disposal_date > '%s')"
        ) % end_date
        return params


class AssetCardReport(models.TransientModel):
    _inherit = "asset.card.report"

    def get_parameters(self):
        params = super().get_parameters()
        params["p_Where"] += " AND COALESCE(asset.is_disposed, false) = false"
        return params
