{
    "name": "AUTO-INFO : Asset Sale/Disposal Fix",
    "version": "15.0.1.0.15",
    "category": "DTR - ERP Accounting",
    "summary": "Allow asset disposal workflow after draft depreciation planning",
    "author": "Dataroot Asia Co., Ltd. AND The Auto-Info Co., Ltd.",
    "license": "OPL-1",
    "depends": [
        "account",
        "om_account_asset",
        "dtr_fixed_assets",
        "dtr_fixed_assets_report",
    ],
    "data": [
        "security/ir.model.access.csv",
        "security/asset_disposal_reversal_groups.xml",
        "views/account_asset_disposal_views.xml",
        "views/account_move_views.xml",
        "wizard/asset_disposal_wizard_views.xml",
    ],
    "pre_init_hook": "pre_init_hook",
    "installable": True,
    "application": False,
}
