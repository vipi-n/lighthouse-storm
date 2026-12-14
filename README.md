# Lighthouse Storm — Procedural Blender Cycles VFX

![Hero Wave Impact](screenshots/01_hero_wave_impact.jpg)

A photorealistic, 100% procedural 3D cinematic VFX sequence built and path-traced entirely in **Blender 5.2 (Cycles)** using Python scripts, Geometry Nodes, procedural PBR/volumetric shaders, Dual-FFT ocean physics, Mantaflow FLIP liquid + OpenVDB sea-spray simulations, and procedural NumPy audio synthesis.

> **Zero premade 3D assets. Zero external textures. Zero AI-generated video.** Every mesh, ocean wave, fluid splash, volumetric cloud, lightning bolt, camera rig, and sound effect is generated procedurally from code.

---

## Visual Gallery (All 5 Scenes)

| Scene 1 — Wide Aerial Stormy Sunset | Scene 2 — Low-Angle Ocean Reveal |
| :---: | :---: |
| ![Scene 1 Wide Aerial Sunset](screenshots/02_scene1_aerial_sunset.jpg) | ![Scene 2 Low Ocean Reveal](screenshots/03_scene2_low_ocean.jpg) |
| *Sweeping aerial push-in over molten sunset Atlantic swells, heavy rain, rotating volumetric Fresnel beam, and distant lightning.* | *Smooth low-angle glide revealing the 35.5-meter rogue wave surging across the dying sunset horizon.* |

| Scene 3 — Monumental Wave Orbit | Scene 4 — Liquid-Crystal Collision |
| :---: | :---: |
| ![Scene 3 Wave Orbit](screenshots/04_scene3_wave_orbit.jpg) | ![Scene 4 Liquid Crystal Surge](screenshots/05_scene4_liquid_surge.jpg) |
| *Aerial orbit behind the granite lighthouse as the translucent emerald 35 m wave rises and lightning splits the sky.* | *Dramatic half-speed impact with 92% refractive FLIP liquid seawater surging up to the lantern room through sunlit silver sea spray.* |

| Scene 5 — Triumphant Dusk Finale |
| :---: |
| ![Scene 5 Dusk Finale](screenshots/06_scene5_dusk_finale.jpg) |
| *Wide pull-back as translucent turquoise seawater cascades off the jagged volcanic basalt island while the unbroken lighthouse sweeps its golden beam into twilight.* |

---

## Key Technical Features

- **Procedural Architecture & Geology (`01_Rocky_Island`, `02_Lighthouse_Hero`):**
  - Jagged volcanic basalt sea stack with Cycles geometric micro-displacement (Voronoi fracture edges + multifractal erosion) and wet rainwater clearcoat (`IOR = 1.333`).
  - Monolithic historic granite lighthouse (inspired by La Jument / Fastnet Rock) with circular armored stone bastion, weathered Breton granite runoff shading, recessed storm door & windows, 28 corbels, wrought-iron gallery railings, helical bronze lantern cage, copper cupola, and rotating first-order Fresnel optic assembly.
- **Stormy Sunset Atmosphere & Real Volumetric Beams (`03_Storm_Atmosphere`, `06_Lighting_And_Lightning`):**
  - Perspective-projected multi-layer FBM storm clouds with wind drift, slowly sinking cloud-veiled setting sun (`4.9° → 1.0°`), atmospheric Mie solar corona, and cloud-crevice-masked sheet lightning + ultra-fine branching distant lightning bolts.
  - 100% real ray-traced volumetric spotlight beams scattering through a homogeneous mist volume (`Storm_Mist_Volume`) with forward Mie anisotropy — no fake mesh cones.
- **Refractive Liquid Ocean & 35.5 m Curling Rogue Wave (`04_Ocean_And_Wave`):**
  - Seamless `2,200 m × 2,200 m` hyperbolic grid (~0.6 m hero resolution) combining non-commensurate Tessendorf `JONSWAP` (215 m swell) and `PHILLIPS` (61 m chop) FFT ocean modifiers.
  - Geometry Nodes plunging curling rogue wave layered directly atop FFT waves so every square meter preserves chaotic wind chop.
  - Physical refractive seawater (`Transmission = 0.86`, `IOR = 1.333`, abyssal seabed plane, `Volume Absorption`, backlit emerald `Translucent BSDF` crest, and shredded lacy foam).
- **Baked Mantaflow FLIP Liquid & OpenVDB Volumetric Sea Spray (`05_Fluid_Simulation`):**
  - High-resolution FLIP liquid collision mesh shaded as 92% transparent liquid-crystal seawater (`Transmission = 0.92`, `Volume Absorption`, frothy curvature-driven tips).
  - Companion 176-voxel effective-detail OpenVDB gas volume driven by hurricane winds, shaded as airy, wind-shredded sunlit silver-ivory ocean spray synced to lightning flashes.
- **Procedural 48 kHz Stereo Cinematic Soundscape (`scripts/generate_soundtrack_v33.py`):**
  - Pure NumPy FFT DSP synthesis generating storm ocean swells, driving gale rain, howling wind formants, frame-synced lightning cracks & rolling sub-bass thunder, wave-on-granite sub-drop impact, rock drainage waterfalls, and a dark D-minor orchestral score.

---

## Repository Structure

```text
.
├── Lighthouse_Storm.blend       # Editable Blender 5.2 master project (organized into 8 collections)
├── PROMPT.md                    # Complete detailed production prompt & refinement log
├── README.md                    # Project overview, visual gallery & pipeline documentation
├── LICENSE                      # MIT License
├── .gitignore                   # Ignores rendered videos, audio, image sequences & fluid caches
├── screenshots/                 # Rendered 1080p stills across all 5 scenes
└── scripts/
    ├── config.py                            # Shared timeline, wave kinematics & portable paths
    ├── build_environment.py                 # Shared mesh/collection helper utilities
    ├── build_cinematography_and_fx.py       # Camera aim & cinema rig utilities
    ├── v2_build_environment.py              # Basalt sea stack, granite lighthouse & storm mist
    ├── v2_build_ocean.py                    # Dual-FFT ocean & 35.5 m curling wave Geometry Nodes
    ├── v2_build_lighting_and_cams.py        # Volumetric beams, lightning bolts, rain & cameras
    ├── v2_refine_ocean_and_light.py         # Storm swell amplitude & lighting calibration
    ├── v2_refine_ocean_v22.py               # Ocean & camera framing polish
    ├── v2_build_and_bake_fluid_and_mist.py  # Mantaflow FLIP liquid & OpenVDB sea-spray setup + bake
    ├── v2_polish_spray_and_speed.py         # Spray dissipation & Cycles performance tuning
    ├── v2_final_polish_and_bench.py         # Benchmark & diagnostic verification script
    ├── v3_sunset_liquid_overhaul.py         # Stormy sunset dusk & transparent liquid water overhaul
    ├── v31_polish_sunset_and_mist.py        # Cloud-veiled sun disc, cloud lightning & silver spray
    ├── v32_final_cinema_polish.py           # Clean reflections, rain proximity fade & choppiness fix
    ├── v33_fix_cameras.py                   # Zero-vibration camera Bezier rebuild & FCurve audit
    ├── generate_soundtrack.py               # 30s 48 kHz procedural stereo storm soundtrack
    ├── generate_soundtrack_v33.py           # Re-timed 17.67s 60 FPS synchronized stereo soundtrack
    ├── render_sequence.py                   # Resumable GPU Cycles frame-sequence renderer (--step)
    ├── render_4k_hero.py                    # 4K UHD (3840x2160) hero still renderer
    ├── assemble_and_verify.py               # Full 1,800-frame FFmpeg H.264 encode + verification
    └── assemble_smooth_fast_v33.py          # Final fast-paced 60 FPS edit assembly + verification
```

---

## Requirements

- **Blender 5.2+** (Cycles GPU recommended: Apple Metal, NVIDIA CUDA/OptiX, or AMD HIP)
- **FFmpeg & FFprobe** available on `PATH` (for video encoding & verification)
- **Python 3.10+** (Blender's bundled Python includes NumPy for soundtrack synthesis)

> **Note on Fluid Caches & Video:** Rendered video (`.mp4`), audio (`.wav`), PNG frame sequences, and multi-gigabyte Mantaflow fluid/OpenVDB caches are intentionally excluded from this repository to keep it lightweight. All scripts regenerate them cleanly on your machine.

---

## Quick Start — Rebuilding & Rendering

### Option A: Open the Included Scene File
1. Open `Lighthouse_Storm.blend` in Blender 5.2+.
2. Re-bake the two Mantaflow fluid domains (`Fluid_Liquid_Impact` and `Fluid_SprayMist_Domain`) into `cache/` via Blender's Physics tab or by running:
   ```bash
   blender --background --python scripts/v2_build_and_bake_fluid_and_mist.py
   ```
3. Render the 4K hero still or full animation sequence:
   ```bash
   # Render 4K hero still -> output/Lighthouse_Storm_4K.png
   blender --background --python scripts/render_4k_hero.py

   # Render 1080p 60 FPS image sequence -> frames_v3/
   blender --background --python scripts/render_sequence.py -- --start 1 --end 1800 --samples 18 --adaptive 0.06 --out-dir frames_v3
   ```

### Option B: Full Procedural Rebuild from Scratch
Run the build pipeline sequentially from the repository root:
```bash
blender --background --python scripts/v2_build_environment.py
blender --background --python scripts/v2_build_ocean.py
blender --background --python scripts/v2_build_lighting_and_cams.py
blender --background --python scripts/v2_refine_ocean_and_light.py
blender --background --python scripts/v2_refine_ocean_v22.py
blender --background --python scripts/v2_build_and_bake_fluid_and_mist.py
blender --background --python scripts/v2_polish_spray_and_speed.py
blender --background --python scripts/v3_sunset_liquid_overhaul.py
blender --background --python scripts/v31_polish_sunset_and_mist.py
blender --background --python scripts/v32_final_cinema_polish.py
blender --background --python scripts/v33_fix_cameras.py
```

### Generate Soundtrack & Assemble Final MP4
```bash
# Synthesize procedural 48 kHz stereo storm soundtrack (using Blender's Python or system Python with NumPy)
python3 scripts/generate_soundtrack_v33.py

# Encode H.264 1080p @ 60 FPS MP4 + synchronized AAC audio & run ffprobe/blackdetect checks
python3 scripts/assemble_smooth_fast_v33.py
```

---

## Prompt Documentation

See [`PROMPT.md`](PROMPT.md) for the complete detailed prompt and iterative visual refinement log used to create this project.

## License

Released under the [MIT License](LICENSE).
