# Lighthouse Storm — Full Detailed Blender VFX Prompt

This document contains:
1. **Master Detailed Prompt (Final Sunset + Liquid Water Edition)** — A complete, self-contained prompt that reproduces the exact final stormy-sunset, transparent-liquid, rock-steady 60 FPS Cycles animation in one go.
2. **Original Session Prompts** — The exact prompts used during creation and iterative refinement.

---

## 1. Master Detailed Prompt (Copy-Paste Ready)

```markdown
Create an incredibly photorealistic, Hollywood-grade cinematic 3D VFX animation entirely inside Blender (Cycles) of a massive 35-meter ocean wave crashing into an isolated historic stone lighthouse on a craggy volcanic sea stack during a violent **stormy sunset / dusk thunderstorm**.

Build everything procedurally using Python scripting, Geometry Nodes, procedural PBR/volumetric shaders, FFT ocean simulation, and Mantaflow fluid + volumetric spray simulations. Do **not** rely on premade 3D scenes, external 3D asset packs, or AI-generated video clips.

---

### 1. Environment & Architecture

- **Volcanic Basalt Sea Stack (`01_Rocky_Island`):**
  - Build a jagged, craggy North Atlantic volcanic basalt island rising sharply out of the sea with Cycles geometric micro-displacement (Voronoi fracture edges + multifractal erosion — no smooth clay-like boulders).
  - Wet obsidian-basalt PBR shading with glistening rainwater clearcoat (`IOR = 1.333`, `Coat Weight = 0.88`, `Roughness = 0.15–0.42`) and darkened wave-splash crevices.
- **Monolithic Historic Granite Lighthouse (`02_Lighthouse_Hero`):**
  - Modeled in the style of La Jument / Fastnet Rock (no toy cottage or oversized modern props): tapered dressed ashlar granite tower anchored onto a circular armored stone bastion.
  - Procedural weathered Breton granite shader with damp vertical rainwater runoff streaks, dark salt/algae lower splash zone, recessed stone window surrounds with warm dim interior panes, heavy recessed oak storm door with warm brass bulkhead sconce, 28 stepped stone corbels supporting a cantilevered gallery deck, slender rusted wrought-iron gallery railings, riveted cast-iron watch room drum, helical bronze lantern astragal cage, thin wet lantern glass (transparent to shadow/diffuse rays), oxidized standing-seam copper cupola with vent ball & lightning spire, and a rotating first-order brass-and-glass Fresnel optic assembly.
- **Stormy Sunset / Dusk Sky & Volumetric Atmosphere (`03_Storm_Atmosphere`):**
  - Set the scene during a violent **stormy sunset / dusk** as the dying sun sinks slowly toward the stormy ocean horizon (`~4.9° → ~1.0°` elevation across the sequence).
  - Use a true 3D perspective cloud-ceiling projection (`u = X / max(Z + 0.085, 0.042)`, `v = Y / max(Z + 0.085, 0.042)`) with multi-layer FBM cumulonimbus clouds (zero distortion/swirls) animated with storm wind drift.
  - Blend brooding charcoal-indigo storm thunderheads overhead with a burning copper-amber-crimson sunset break along the horizon behind the approaching wave.
  - Render a realistic-scale setting sun disc (`~0.35°–0.65°` angular radius, partially veiled by drifting dark storm clouds — never oversized) surrounded by a wide soft atmospheric Mie solar corona glow.
  - Add a compact homogeneous atmospheric mist volume (`Storm_Mist_Volume`) with forward-scattering Mie anisotropy (`~0.74`) so the rotating lighthouse beams are **100% real ray-traced volumetric spotlight shafts** (never fake mesh cones).
- **Heavy Directional Storm Rain (`07_Rain_And_Atmosphere_FX`):**
  - Build a camera-tracking Geometry Nodes rain volume of thousands of fine zero-emission wind-driven raindrops with true Cycles shutter motion blur (`shutter = 0.45`) and a smooth near-lens View-Z proximity fade (`7 m–16 m`) so raindrops never photobomb close to the camera lens.

---

### 2. Ocean, Transparent Liquid Water & Fluid Physics

- **Endless Turbulent Dual-FFT Ocean (`04_Ocean_And_Wave`):**
  - Build a seamless `2,200 m × 2,200 m` hyperbolic high-resolution ocean grid (~0.6 m resolution around the hero island) stretching to the horizon.
  - Stack two non-commensurate Tessendorf FFT Ocean modifiers (`JONSWAP` 215 m primary storm swell + `PHILLIPS` 61 m crossing chop) with controlled choppiness (`≤ 0.92`) so steep storm swells never self-intersect or fold into dark seams, animated smoothly via physical simulation time.
  - Layer a Geometry Nodes **35.5-meter plunging curling rogue wave** directly on top of the FFT ocean so every square meter of the colossal rising wave face preserves chaotic wind-driven chop, deep pre-wave suction trough, asymmetric concave front wall, forward plunging overhang curl, and natural crest dissipation after impact.
- **Truly Liquid, Transparent, Refractive Seawater (No Solid/Plastic/Snow-Blanket Look):**
  - Place a dark abyssal seabed plane (`Ocean_Seabed_Floor` at `Z = -28 m`) beneath the ocean so refractive rays have genuine physical depth.
  - Shade the ocean with `Principled BSDF` (`IOR = 1.333`, `Transmission Weight = 0.86`, wet mirror-glossy micro-capillary Fresnel `Roughness = 0.022–0.072`, 3-octave animated capillary bump, `Coat Weight = 0.48`) paired with physical `Volume Absorption`.
  - Add backlit sea-glass emerald-jade `Translucent BSDF` along the thin upper curling wave wall (`crest_mask`) so low grazing sunset light and lightning illuminate the towering translucent crest from behind.
  - Break sea foam into delicate, torn, backlit lacy whitewater veins using multi-frequency FBM noise — never opaque snow caps or solid white strips.
- **Baked Mantaflow FLIP Liquid + OpenVDB Volumetric Sea-Spray Mist (`05_Fluid_Simulation`):**
  - Build a watertight closed collider around the rocky island and lighthouse tower (`Fluid_Collider`) and bake a high-detail Mantaflow **FLIP liquid simulation** (`res ≥ 104`, `mesh_scale = 2`, crisp un-smoothed splash tendrils) triggered as the 35 m wave collides with the tower, splits around the stonework, surges up toward the lantern gallery, and drains down across the basalt ledges.
  - Shade the FLIP liquid as **92% transparent refractive liquid-crystal seawater** (`IOR = 1.333`, `Transmission = 0.92`, `Roughness = 0.024`, seawater `Volume Absorption`, delicate aerated whitewater froth only on highest-curvature splash tips) — never solid grey or clay-like.
  - Bake a companion Mantaflow **Gas / OpenVDB volumetric sea-spray mist simulation** (`res ≥ 88`, `noise_scale = 2` → 176-voxel effective detail) driven by hurricane cross-winds and turbulence.
  - Shade the spray mist as **airy, billowing, wind-shredded sunlit silver-white-and-pale-champagne ocean vapor** (`Color = (0.99, 0.99, 1.0)`, `Anisotropy = 0.74`, translucent shredded density `~0.044`, height-graded clean white → pale sunlit ivory scattering synced to lightning flashes) — never opaque cotton walls or muddy brown smoke.

---

### 3. Lighting, Reflections & Visual Quality (`06_Lighting_And_Lightning`)

- Render in **Blender Cycles (GPU-accelerated)** with `AgX - Punchy` color management, real shutter motion blur, subtle 35 mm optical glare/halation in the GPU Compositor, and balanced cool-twilight vs. fiery-sunset contrast.
- **Physical Setting Sun (`Sunset_Dying_Sun`):** Low grazing amber-copper directional sun aligned precisely with the horizon sun disc (`angle = 1.6°`, `visible_glossy = True`, `visible_volume_scatter = False`) that slowly dims and reddens as it sinks, skimming molten golden-orange specular glints across every choppy liquid wave crest and wet basalt crag.
- **Twin Volumetric Lighthouse Beams (`LH_Beam_Spot_A/B`):** Powerful warm 3100 K opposing maritime spotlights (`visible_volume_scatter = True`) rotating continuously inside the Fresnel optic, slicing crisp golden shafts through rain, mist, and exploding sea spray.
- **Clean Ambient Fill (Zero Fake Softbox Reflections):** Use cool twilight overcast fill lights for wet shadow detail on the granite and cliffs, with **`visible_glossy = False` and `visible_volume_scatter = False`** so glossy ocean waves reflect ONLY the real cloud-textured sunset sky, real setting sun, and lighthouse beam — never hard-edged artificial light discs.
- **Cloud-Sculpted Storm Lightning:** Combine ultra-fine branching distant cloud-to-sea lightning bolts with cloud-crevice-masked world sheet-lightning flashes and wave-crest backlighting (`visible_glossy = False`, `visible_volume_scatter = False`) so lightning dramatically illuminates rolling 3D storm clouds, the translucent emerald wave wall, and airborne spray without washing the sky flat grey.

---

### 4. Cinematic Sequence, Smooth Camera Work & Punchy Pacing (`08_Cinematic_Cameras`)

Keep camera motion **rock-steady and cinematic** (smooth `AUTO_CLAMPED` Bezier curves on every camera, zero high-frequency jitter or earthquake vibration) and maintain **brisk, high-energy pacing** (never sluggish or overly stretched):

1. **Scene 1 — Wide Aerial Sunset (`~3.7 s`):** Sweeping helicopter push-in over endless violent molten-bronze-and-indigo Atlantic swells, heavy rain, rotating golden lighthouse beam, dying sun on the fiery horizon, and a crisp distant lightning strike.
2. **Scene 2 — Low-Angle Ocean Reveal (`~2.5 s`):** Smooth, brisk low-angle glide just above the turbulent swells revealing the colossal 35 m wave surging rapidly across the sunset horizon toward the lighthouse.
3. **Scene 3 — Monumental Wave Orbit (`~2.5 s`):** Dynamic aerial orbit around the granite tower as the towering 35 m curling wave rises directly behind it; lightning splits the stormy sunset sky and backlights the translucent emerald sea-glass crest.
4. **Scene 4 — Explosive Half-Speed Collision (`~4.0 s`):** Iconic 3/4 broadside shot on a smooth cinema crane with only a subtle, heavy low-frequency impact cushion (no earthquake buzz). Run the impact at crisp **~0.5× dramatic half-speed slow motion** (powerful and violent, never crawling/frozen) as the wave slams the tower, explodes in billowing silver spray and refractive emerald liquid sheets surging up to the lantern room, and flashes with lightning.
5. **Scene 5 — Triumphant Dusk Pull-Back Finale (`~5.0 s`):** Accelerate smoothly back to real-time as the wide camera pulls back; translucent turquoise water cascades off the dark basalt rocks while the unbroken lighthouse sweeps its golden beam into deepening twilight, ending with a dramatic distant lightning strike over the stormy sunset horizon.

---

### 5. Synchronized Sound Design

Procedurally synthesize and master (`48 kHz` stereo WAV, `-1.0 dBFS` peak, soft-knee cinema limiting) a frame-accurate cinematic soundtrack containing:
- Deep roaring storm ocean swells, surging breakers, and Scene 5 rock-ledge drainage waterfalls.
- Heavy stereo gale rainfall with subtle acoustic slow-motion depth during Scene 4.
- Howling coastal winds whistling around the stone tower and iron railings.
- Sharp electric lightning cracks + deep rolling stereo sub-bass thunder synced to the exact millisecond of every visual bolt.
- Cataclysmic wave-on-granite sub-drop (`62 Hz → 28 Hz`), structural slam, and spray roar locked to the exact wave contact frame.
- Subtle dark D-minor orchestral brass/cello tension score, accelerating heartbeat pulse before impact, and a noble resilient chord resolution as the lighthouse stands unbroken.

---

### 6. Technical Requirements & Autonomous Execution

- **Resolution & Frame Rate:** `1920 × 1080` minimum, **native 60 FPS**, 16:9 aspect ratio.
- **Encoding (X/Twitter-ready MP4):** H.264 (`libx264`, High@L4.2, `-crf 18`, `-maxrate 20M`, `yuv420p`, `bt709`, `+faststart`) + `48 kHz / 320 kbps` stereo AAC audio.
- **4K Hero Thumbnail:** Render a high-sample `3840 × 2160` 4K UHD hero still of the peak translucent sunset wave crashing into the lighthouse (`Lighthouse_Storm_4K.png`).
- **Autonomous Pipeline:**
  1. Detect available CPU/GPU/RAM/storage and configure GPU Cycles + GPU OpenImageDenoise + GPU Compositor.
  2. Organize all objects, materials, simulations, cameras, and lights into named collections.
  3. Bake all Mantaflow liquid & volumetric mist caches to absolute disk paths.
  4. Audit every camera's FCurve acceleration to guarantee zero unwanted vibration.
  5. Render and visually inspect diagnostic test frames across all 5 scenes, iteratively fixing any visual, lighting, shader, reflection, or physics defects before full rendering.
  6. Render the complete sequence to resumable PNG frames, assemble the final MP4 with synchronized audio using FFmpeg, verify with `ffprobe` + `blackdetect` (zero missing or black frames), and visually inspect frames extracted directly from the encoded MP4.
- **Final Deliverables:**
  - `Lighthouse_Storm.blend` — Complete editable Blender project.
  - `Lighthouse_Storm_Final.mp4` — Verified final cinematic video with synchronized soundtrack.
  - `Lighthouse_Storm_4K.png` — 4K UHD cinematic hero still.
```

---

## 2. Original Prompts Used in This Session

### Initial Prompt
> Create an incredibly photorealistic, cinematic 3D animation in Blender of a massive ocean wave crashing into an isolated lighthouse during a violent nighttime thunderstorm. I want a professional Hollywood-quality VFX sequence, with extreme attention to detail, realistic physics, atmospheric lighting, and cinematic storytelling. *(Included full sections 1–8 covering Environment, Ocean & Water Physics, 5-Scene Cinematic Sequence, Lighting & Visual Quality, Sound Design, 1080p 60 FPS MP4 Technical Requirements, Autonomous Execution, and Mandatory Rendering & Final Delivery of `Lighthouse_Storm.blend`, `Lighthouse_Storm_Final.mp4`, and `Lighthouse_Storm_4K.png`.)*

### Iterative Refinement Prompts
1. **Photorealism rebuild:** *"its not looking good, i want it to be real looking, its very bad rn"* → Triggered complete V2 ground-up rebuild (monolithic La Jument granite lighthouse, micro-displaced basalt sea stack, dual-FFT JONSWAP/PHILLIPS ocean, perspective clouds, real volumetric spotlight beams, baked Mantaflow FLIP liquid + OpenVDB volumetric spray mist).
2. **Sunset dusk + liquid transparency:** *"the water and other things still lookong so solid make it not night but and sun is downning during that time"* → Triggered V3 stormy-sunset dusk overhaul with slowly setting sun, seabed depth plane, 86–92% refractive transparent liquid seawater, backlit emerald wave translucency, airy sunlit silver sea spray, and elimination of fake glossy light-disc reflections.
3. **Camera stability & faster pacing:** *"why its vibrating so much like its earthquake, its not good, dont birate that much, also dont make this much slow"* → Fixed broken Bezier handles on `Cam_02` (2,195× smoother), replaced high-frequency earthquake jitter on `Cam_04` with a smooth cinema crane + subtle low-frequency impact cushion (560× smoother), tightened pacing to a high-energy 17.67 s native 60 FPS cut with crisp half-speed (`~0.54×`) collision slow-mo, and re-synced the stereo soundtrack.
