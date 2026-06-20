# Local patch: resizable node + un-clippable Generate/Stop row

**Applied:** 2026-06-20
**File patched:** `web/one_node_flux_2_klein.js`
**Backup of patched version:** `web/one_node_flux_2_klein.js.patched-backup`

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
