from importlib import util
from pathlib import Path


def _load_hooks_module():
    hooks_path = Path(__file__).resolve().parents[2] / "hooks.py"
    spec = util.spec_from_file_location("autoinfo_asset_sale_fix_hooks", hooks_path)
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def migrate(cr, installed_version):
    hooks = _load_hooks_module()
    hooks.run_disposal_migration(cr)
