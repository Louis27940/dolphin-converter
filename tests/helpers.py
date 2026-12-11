"""Utilitaires partages pour la suite de tests Dolphin Converter."""

import importlib.machinery
import importlib.util
from pathlib import Path
from types import ModuleType

_CACHED_MODULE: ModuleType | None = None


def load_module() -> ModuleType:
    """Charge bin/dolphin-convert une seule fois en tant que module Python."""
    global _CACHED_MODULE
    if _CACHED_MODULE is None:
        script_path = Path(__file__).parent.parent / "bin" / "dolphin-convert"
        loader = importlib.machinery.SourceFileLoader("dolphin_convert", str(script_path))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        if spec is None:
            raise RuntimeError(f"Impossible de charger le module depuis {script_path}")
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)
        _CACHED_MODULE = module
    return _CACHED_MODULE
