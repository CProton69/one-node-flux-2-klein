# Patch Notes

## 2026-06-22 — IDEO4 pill: apply user LoRAs

The Ideogram4 pill never injected user LoRAs (unlike t2i/i2i/inpaint/outpaint/faceswap),
so a selected LoRA was silently ignored. Now the ideogram4 submit branch routes the
conditional model through `_applyLoRAs`: `ID4:unet → LoraLoaderModelOnly chain → ID4:cfgover`.
No-op when no LoRAs are selected; the unconditional model (`ID4:unet_uncond`) stays base.
LoRA must be trained for the Ideogram4 architecture (e.g. ai-toolkit ideogram4 trainer).

Also wired the IDEO4 sampler to the UI dropdown: the branch now sets
`ID4:samplersel.sampler_name` from `S.sampler` (was hardcoded to `euler` in the
template), so the node's sampler picker affects Ideogram4 generations.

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

---

# Local patches

**File patched:** `web/one_node_flux_2_klein.js` (+ `workflows/edit_workflow.json`)
**Backup of patched version:** `web/one_node_flux_2_klein.js.patched-backup`

---

## Patch 2 (2026-06-20): more image uploads — Edit (4 refs) + IDEO4 (4 refs)

**Edit mode — 4 reference-image slots (was 2).**
- `workflows/edit_workflow.json`: added img3 (`FK:393/363/332/333/331`) and img4
  (`FK:493/463/432/433/431`) node chains (LoadImage → ImageScaleToTotalPixels →
  VAEEncode → ReferenceLatent pos/neg), mirroring img2. Chain stacks 1→2→3→4.
- `web/one_node_flux_2_klein.js`:
  - WF id-map: added `loadImage3/4`, `scaleImg3/4`, `vaeEnc3/4`, `refPos3/4`,
    `refNeg3/4`.
  - State: `image3Name`/`image4Name` in defaults, persist, generate-meta, and
    gallery-meta restore.
  - UI: `dims3Lbl`/`dims4Lbl`, `img3Card`/`img4Card` via `_mkImgCard`,
    `imgSlotsRow` now wraps (`flexWrap:wrap`) to fit 4 slots; `_refreshAllDims()`
    replaces the hard-coded 2-label refresh; `_useSizeSource` accepts img3/img4.
  - Paste menu: "Image 3"/"Image 4" entries.
  - Submit: replaced the binary `hasImg2` block with a **dynamic chain** — stacks
    all present images in order, rewires each ref's `conditioning` to the prior
    present ref (handles gaps like img1+img3), deletes absent image nodes, and
    points the sampler at the tail. Size-source rewire generalized to img3/img4.

**IDEO4 — up to 4 reference images (was 1).** JS only; no template change.
- State: `ideoImage2/3/4` in defaults + persist.
- UI: `ideoImgPanel` now renders 4 `ImgSlot`s in a wrapping row.
- Submit: the refiner (`ln`/gemma4) reads only ONE image, so present images are
  **stitched into a single composite** with core `ImageStitch`
  (`comfy_extras/nodes_images.py`): 2=side-by-side, 3=two-over-one, 4=2×2 grid.
  Composite feeds `ID4:refiner.image`; the steering prompt is pluralized.

---

## Patch 1 (2026-06-20): resizable node + un-clippable Generate/Stop row

## Problem
1. The node was hard-locked to a fixed size: `resizable=false`, and `onResize`
   force-reset the size on every drag — so dragging the edge "shrank" it.
2. **Root cause of the clipped Stop button:** the inner UI is laid out in a
   container (`scrollEl` / `pad`) whose height is a *fixed* `_uiH = NODE_H -
   titleH - 4` (≈517px). That math subtracts the title bar but **not** the
   input-slot area (model / clip / vae). When those inputs exist, the real
   widget area is shorter than 517px, so the bottom row (Generate / **Stop**)
   is pushed below the node's bottom edge and clipped by `overflow:hidden`.

## Fix (options "A" resizable + "C" un-clippable Stop row)
- **A:** `resizable=true`; `onResize` now only clamps to a minimum (width locked
  to the designed 980px, height floor = slots + NODE_H) instead of force-fixing.
- **C:** a new `_fkFitUi()` helper + `ResizeObserver` sizes `scrollEl`/`pad` to
  the **real** widget-wrapper height every time it changes, instead of the fixed
  `_uiH`. The Generate/Stop row then always sits at the true bottom — never
  clipped — regardless of how many input slots are present or how the node is
  resized. It is re-invoked on build, on cached-node restore, on resize, on
  ext-loader toggle, and on fullscreen exit.

> The diffs below are the *original* A/C sketch and are kept for reference only.
> The authoritative current implementation lives in the working file and in
> `web/one_node_flux_2_klein.js.patched-backup`. Search the source for the
> marker comment `_fkFitUi` to find every touch point.

If a node update overwrites `web/one_node_flux_2_klein.js`, restore the working
copy with:

```bash
cp web/one_node_flux_2_klein.js.patched-backup web/one_node_flux_2_klein.js
```

...or reapply the five edits below by hand.

---

### 1. Enable resizing — `onNodeCreated` (~line 479)
```diff
-      this.color=C.bg0;this.bgcolor=C.bg0;this.resizable=false;
+      this.color=C.bg0;this.bgcolor=C.bg0;this.resizable=true;
```

### 2. `onResize` — clamp to a content-aware minimum instead of force-fixing (~line 508)
```diff
-    nodeType.prototype.onResize=function(){
-      const slotH=(LiteGraph.NODE_SLOT_HEIGHT||20);
-      const n=(this.inputs||[]).length;
-      this.size=[NODE_W,NODE_H+n*slotH];
-    };
+    nodeType.prototype.onResize=function(size){
+      // Lock width to the designed layout, but allow the user to drag taller.
+      // Height floor = input-slot area + the actual content height so the
+      // Generate/Stop row can never be clipped below the node's bottom edge.
+      const slotH=(LiteGraph.NODE_SLOT_HEIGHT||20);
+      const n=(this.inputs||[]).length;
+      const contentH=Math.max(NODE_H,(this._fkRoot&&this._fkRoot.scrollHeight)||NODE_H);
+      const minH=n*slotH+contentH;
+      const s=size||this.size;
+      s[0]=NODE_W;
+      if(s[1]<minH) s[1]=minH;
+      this.size[0]=s[0];
+      this.size[1]=s[1];
+    };
```

### 3. Reload/restore path `addDOMWidget` (~line 494)
```diff
+        this._fkRoot=cached.root;
         this.addDOMWidget("fk_ui","div",cached.root,{
           getValue(){return null;},setValue(){},serialize:false,
-          computeSize(){return[NODE_W,NODE_H];},
+          computeSize(){return[NODE_W,Math.max(NODE_H,cached.root.scrollHeight||NODE_H)];},
         });
         this.setSize([NODE_W,NODE_H]);
         requestAnimationFrame(()=>{
+          try{ const sz=this.computeSize(); this.setSize([NODE_W,sz[1]]); this.setDirtyCanvas(true,true); }catch(e){}
           let el=cached.root;
           for(let i=0;i<6;i++){ el=el?.parentElement; if(!el)break; el.querySelectorAll("[class*='bg-node-component-surface']").forEach(b=>b.style.display="none"); }
         });
```

### 4. Fresh-build path `addDOMWidget` (~line 9111)
```diff
       const _slotHInit=(self.inputs||[]).length*(LiteGraph.NODE_SLOT_HEIGHT||20);
+      this._fkRoot=root;
       this.addDOMWidget("fk_ui","div",root,{
         getValue(){return null;},setValue(){},serialize:false,
-        computeSize(){return[NODE_W,NODE_H];},
+        // Grow the widget box to fit real content so the Generate/Stop row is never clipped.
+        computeSize(){return[NODE_W,Math.max(NODE_H,root.scrollHeight||NODE_H)];},
       });
       this.setSize([NODE_W,NODE_H+_slotHInit]);
+      // After first layout, resize the node to fit its content height.
+      requestAnimationFrame(()=>{
+        try{ const sz=this.computeSize(); this.setSize([NODE_W,sz[1]]); this.setDirtyCanvas(true,true); }catch(e){}
+      });
```

### 5. External-loader toggle `_applyExtLoaders` — fit to content (~line 955)
Enable branch:
```diff
-          const n=(node.inputs||[]).length;
-          node.size=[NODE_W, NODE_H+n*_slotH];
-          node.setDirtyCanvas(true,true);
+          const n=(node.inputs||[]).length;
+          const _fit=()=>{
+            const contentH=Math.max(NODE_H,(node._fkRoot&&node._fkRoot.scrollHeight)||NODE_H);
+            node.size=[NODE_W, n*_slotH+contentH];
+            node.setDirtyCanvas(true,true);
+          };
+          _fit();
+          requestAnimationFrame(_fit);
```
Disable branch:
```diff
-          node.size=[NODE_W, NODE_H];
-          node.setDirtyCanvas(true,true);
+          const _fitOff=()=>{
+            const contentH=Math.max(NODE_H,(node._fkRoot&&node._fkRoot.scrollHeight)||NODE_H);
+            node.size=[NODE_W, contentH];
+            node.setDirtyCanvas(true,true);
+          };
+          _fitOff();
+          requestAnimationFrame(_fitOff);
```
