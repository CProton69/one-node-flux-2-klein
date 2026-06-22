"""one-node-flux-2-klein — ComfyUI custom node.

Backend safety net: importing .nodes executes the whole module, including every
PromptServer route registration. If a ComfyUI update changes folder_paths /
PromptServer / aiohttp in a way that raises at import time, we swallow it here,
log a clear warning, and expose empty mappings so ComfyUI's custom-node loader
keeps going instead of aborting the whole startup. See COMPAT.md.
"""

WEB_DIRECTORY = "./web"

try:
    from .nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS
except Exception as e:  # noqa: BLE001 — last-resort guard around 3rd-party API drift
    import traceback
    print(f"[FluxKlein] backend import failed — node disabled (ComfyUI update?): {e}")
    traceback.print_exc()
    NODE_CLASS_MAPPINGS = {}
    NODE_DISPLAY_NAME_MAPPINGS = {}

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
