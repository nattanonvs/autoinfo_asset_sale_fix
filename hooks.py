import logging


_logger = logging.getLogger(__name__)


def _table_exists(cr, table_name):
    cr.execute("SELECT to_regclass(%s)", (table_name,))
    return bool(cr.fetchone()[0])


def _column_exists(cr, table_name, column_name):
    cr.execute(
        """
        SELECT 1
        FROM information_schema.columns
        WHERE table_name = %s AND column_name = %s
        """,
        (table_name, column_name),
    )
    return bool(cr.fetchone())


def _rename_column_if_needed(cr, table_name, old_name, new_name):
    if not _table_exists(cr, table_name):
        return
    if not _column_exists(cr, table_name, old_name) or _column_exists(
        cr, table_name, new_name
    ):
        return
    _logger.info("Renaming column %s.%s -> %s", table_name, old_name, new_name)
    cr.execute(
        'ALTER TABLE "%s" RENAME COLUMN "%s" TO "%s"'
        % (table_name, old_name, new_name)
    )


def _rename_table_if_needed(cr, old_name, new_name):
    if not _table_exists(cr, old_name) or _table_exists(cr, new_name):
        return
    _logger.info("Renaming table %s -> %s", old_name, new_name)
    cr.execute('ALTER TABLE "%s" RENAME TO "%s"' % (old_name, new_name))


def _rename_sequence_if_needed(cr, old_name, new_name):
    if not _table_exists(cr, "pg_class"):
        return
    cr.execute("SELECT to_regclass(%s), to_regclass(%s)", (old_name, new_name))
    old_regclass, new_regclass = cr.fetchone()
    if not old_regclass or new_regclass:
        return
    _logger.info("Renaming sequence %s -> %s", old_name, new_name)
    cr.execute('ALTER SEQUENCE "%s" RENAME TO "%s"' % (old_name, new_name))


def _rename_xmlid_if_needed(cr, old_name, new_name):
    cr.execute(
        """
        UPDATE ir_model_data
           SET name = %s
         WHERE module = 'autoinfo_asset_sale_fix'
           AND name = %s
           AND NOT EXISTS (
               SELECT 1
                 FROM ir_model_data existing
                WHERE existing.module = 'autoinfo_asset_sale_fix'
                  AND existing.name = %s
           )
        """,
        (new_name, old_name, new_name),
    )


def _get_xmlid_res_id(cr, module, xmlid_name):
    cr.execute(
        """
        SELECT res_id
          FROM ir_model_data
         WHERE module = %s
           AND name = %s
         LIMIT 1
        """,
        (module, xmlid_name),
    )
    row = cr.fetchone()
    return row[0] if row else False


def _ensure_group_xmlid(cr, xmlid_name, group_name):
    cr.execute(
        """
        SELECT data.id
          FROM ir_model_data data
         WHERE data.module = 'autoinfo_asset_sale_fix'
           AND data.name = %s
        """,
        (xmlid_name,),
    )
    if cr.fetchone():
        return
    category_id = _get_xmlid_res_id(cr, "base", "module_category_accounting")
    if category_id:
        cr.execute(
            """
            SELECT grp.id
              FROM res_groups grp
             WHERE grp.name = %s
               AND grp.category_id = %s
             LIMIT 1
            """,
            (group_name, category_id),
        )
        row = cr.fetchone()
    else:
        row = None
    if not row:
        cr.execute(
            """
            SELECT grp.id
              FROM res_groups grp
             WHERE grp.name = %s
             ORDER BY grp.id
             LIMIT 1
            """,
            (group_name,),
        )
        row = cr.fetchone()
    if not row:
        return
    cr.execute(
        """
        INSERT INTO ir_model_data (module, name, model, res_id, noupdate)
        VALUES ('autoinfo_asset_sale_fix', %s, 'res.groups', %s, false)
        """,
        (xmlid_name, row[0]),
    )


def _rename_model_if_needed(cr, old_model, new_model):
    cr.execute(
        """
        UPDATE ir_model
           SET model = %s
         WHERE model = %s
           AND NOT EXISTS (
               SELECT 1 FROM ir_model existing WHERE existing.model = %s
           )
        """,
        (new_model, old_model, new_model),
    )
    cr.execute(
        """
        UPDATE ir_model_fields
           SET relation = %s
         WHERE relation = %s
        """,
        (new_model, old_model),
    )


def _rename_field_metadata_if_needed(cr, model_name, old_name, new_name):
    cr.execute(
        """
        UPDATE ir_model_fields
           SET name = %s
         WHERE model = %s
           AND name = %s
           AND NOT EXISTS (
               SELECT 1
                 FROM ir_model_fields existing
                WHERE existing.model = %s
                  AND existing.name = %s
           )
        """,
        (new_name, model_name, old_name, model_name, new_name),
    )


def _backfill_asset_disposal_columns(cr):
    backfill_columns = (
        ("sale_date", "disposal_date", "disposal_date IS NULL"),
        ("sale_move_id", "disposal_move_id", "disposal_move_id IS NULL"),
        (
            "sale_note",
            "disposal_note",
            "(disposal_note IS NULL OR disposal_note = '')",
        ),
    )
    for old_name, new_name, empty_domain in backfill_columns:
        if not (
            _column_exists(cr, "account_asset_asset", old_name)
            and _column_exists(cr, "account_asset_asset", new_name)
        ):
            continue
        _logger.info(
            "Backfilling account_asset_asset.%s into %s", old_name, new_name
        )
        cr.execute(
            """
            UPDATE account_asset_asset
               SET {new_name} = {old_name}
             WHERE {old_name} IS NOT NULL
               AND {empty_domain}
            """.format(new_name=new_name, old_name=old_name, empty_domain=empty_domain)
        )


def _backfill_asset_disposal_flags(cr):
    if not (
        _column_exists(cr, "account_asset_asset", "is_sold")
        and _column_exists(cr, "account_asset_asset", "is_disposed")
    ):
        return
    _logger.info("Backfilling account_asset_asset.is_sold into is_disposed")
    cr.execute(
        """
        UPDATE account_asset_asset
           SET is_disposed = COALESCE(is_sold, FALSE)
         WHERE COALESCE(is_sold, FALSE) = TRUE
           AND COALESCE(is_disposed, FALSE) = FALSE
        """
    )


def run_disposal_migration(cr):
    asset_column_renames = (
        ("sale_date", "disposal_date"),
        ("sale_move_id", "disposal_move_id"),
        ("sale_note", "disposal_note"),
        ("is_sold", "is_disposed"),
    )
    wizard_column_renames = (("sale_date", "disposal_date"),)

    for old_name, new_name in asset_column_renames:
        _rename_column_if_needed(cr, "account_asset_asset", old_name, new_name)
        _rename_field_metadata_if_needed(cr, "account.asset.asset", old_name, new_name)

    _backfill_asset_disposal_columns(cr)
    _backfill_asset_disposal_flags(cr)

    _rename_table_if_needed(cr, "asset_sale_wizard", "asset_disposal_wizard")
    _rename_sequence_if_needed(
        cr, "asset_sale_wizard_id_seq", "asset_disposal_wizard_id_seq"
    )
    for old_name, new_name in wizard_column_renames:
        _rename_column_if_needed(cr, "asset_disposal_wizard", old_name, new_name)
        _rename_field_metadata_if_needed(
            cr, "asset.sale.wizard", old_name, new_name
        )
        _rename_field_metadata_if_needed(
            cr, "asset.disposal.wizard", old_name, new_name
        )

    _rename_model_if_needed(cr, "asset.sale.wizard", "asset.disposal.wizard")

    xmlid_renames = (
        ("model_asset_sale_wizard", "model_asset_disposal_wizard"),
        ("access_asset_sale_wizard_user", "access_asset_disposal_wizard_user"),
        ("group_asset_sale_reversal", "group_asset_disposal_reversal"),
        ("view_asset_sale_wizard_form", "view_asset_disposal_wizard_form"),
        ("view_account_asset_form_sale_fix", "view_account_asset_form_disposal_fix"),
    )
    for old_name, new_name in xmlid_renames:
        _rename_xmlid_if_needed(cr, old_name, new_name)
    _ensure_group_xmlid(cr, "group_asset_disposal_reversal", "Asset Disposal Reversal")


def pre_init_hook(cr):
    run_disposal_migration(cr)
