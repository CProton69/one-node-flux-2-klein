# Patch Notes

## 2026-06-22 — ComfyUI update-hardening

Make the node resilient to ComfyUI updates that change the frontend/backend surfaces it
depends on. Hardening only — no behavior change on the healthy path.

- **JS compat shim** (`FK_COMPAT` near top of `web/one_node_flux_2_klein.js`): centralizes
  every fragile ComfyUI touchpoint (`LiteGraph.NODE_SLOT_HEIGHT/NODE_TITLE_HEIGHT`,
  `node.addDOMWidget`) behind one object with feature-detection + fallbacks. One place to fix
  next time an update breaks something.
- **Fail-soft registration/build**: `beforeRegisterNodeDef`, `onNodeCreated`, and `_buildUI`
  bodies wrapped in try/catch. A broken ComfyUI API now logs `[FluxKlein] …` and renders a
  small fallback message instead of a blank/dead node or breaking the extension loop.
- **Backend guards**: `__init__.py` import and `nodes.py` route registration wrapped so a
  `PromptServer`/`folder_paths` API change logs a warning instead of aborting ComfyUI's
  custom-node load.
- **`COMPAT.md`**: new manifest of the exact ComfyUI surfaces the node touches + known-good
  ComfyUI version (`v0.25.1`).

Backups: `*.bak-20260622-161203` (js, nodes.py, __init__.py).
