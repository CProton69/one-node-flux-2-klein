# ComfyUI Compatibility Manifest

This node deliberately takes over its own rendering, so it leans on several ComfyUI
internals. When a ComfyUI update breaks the node, this is the checklist of every surface
it touches — fix the shim, not the call sites.

**Known-good ComfyUI version: `v0.25.1`**

## Where to fix things first
- **JS:** `web/one_node_flux_2_klein.js` → the `FK_COMPAT` object at the top of the file is
  the single point of contact for LiteGraph + DOM-widget APIs. Patch there.
- **Python:** `__init__.py` wraps the `from .nodes import …` so any import-time backend
  failure disables the node (with a logged reason) instead of aborting ComfyUI startup.

## Frontend surfaces (`web/one_node_flux_2_klein.js`)
| Surface | Used for | Risk | Guard |
|---|---|---|---|
| `import {app} from ../../scripts/app.js` | extension registration, `app.graph` | low (stable shim) | — |
| `import {api} from ../../scripts/api.js` | `fetchApi`, `apiURL`, `clientId`, events | low | — |
| `app.registerExtension({name, beforeRegisterNodeDef})` | node hook | low | body in try/catch |
| `nodeType.prototype.{onNodeCreated,onResize,onDrawConnections,getSlotMenuOptions}` | full render takeover | med | `onNodeCreated` in try/catch → fallback UI |
| `node.addDOMWidget(name,type,el,opts)` | mount the UI `<div>` | **high** | `FK_COMPAT.addDOMWidget` (feature-detect + try/catch) |
| `LiteGraph.NODE_SLOT_HEIGHT` / `NODE_TITLE_HEIGHT` | node sizing | med | `FK_COMPAT.slotH()/titleH()` (fallback 20/30) |
| Tailwind class `bg-node-component-surface` (Nodes 2.0 badge hide) | cosmetic | high but fail-safe | best-effort DOM walk; badge just reappears if class renamed |
| Core endpoints `/prompt /queue /interrupt /upload/image /object_info/KSampler` | run/queue/upload | low | — |

## Backend surfaces (`nodes.py`)
| Surface | Used for | Risk |
|---|---|---|
| `import folder_paths` + `get_folder_paths/get_input_directory/get_output_directory/models_dir` | model/IO path scans | low |
| `from server import PromptServer` + `PromptServer.instance.routes.{get,post}` | `/flux_klein/*` routes | low |
| `from aiohttp import web` | route responses | low |

All `nodes.py` routes register at **import time**, so the `__init__.py` try/except is the
single backend safety net — no per-route wrapping needed.

## Recovery procedure after a breaking update
1. Open the browser console, look for `[FluxKlein] …` errors (registration / addDOMWidget /
   onNodeCreated), or the ComfyUI server log for `[FluxKlein] backend import failed`.
2. Map the failing call to the table above and patch `FK_COMPAT` (JS) or the import (Python).
3. `node --check web/one_node_flux_2_klein.js` and `python -m py_compile nodes.py __init__.py`.
4. Hard-reload the browser, confirm the node renders + a t2i run works.
5. Bump "Known-good ComfyUI version" above and note the fix in `PATCH_NOTES.md`.
