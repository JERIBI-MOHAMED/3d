# Twisted textured lamp (Blender)

Run `lamp_blender.py` in Blender (Scripting tab > Open > Run Script) or headless:
`blender -b -P lamp_blender.py -- ./stl`

Parts (mm): `lamp_shade.stl`, `lamp_base.stl`, `lamp_cap.stl` (already generated in `stl/`).
All dimensions are parameters at the top of the script.

Print notes
- Shade: upright, no supports, 0.4 mm nozzle, 0.2 mm layers, 2-3 perimeters, 0% infill, white/natural PLA or PETG (translucent). Prefer a cool LED bulb (PLA softens ~60 C).
- Base: upright. Cap: flat on the bed. 4 x M3x16 screws (self-tapping in 2.6 mm pilot holes).
- E14 holder fits the 36 mm hole. Cable exits through the side slot.
- **E27:** `stl/lamp_base_e27.stl` is the same base with a **40.5 mm** hole, for E27 holders with a threaded outer ring. It's cut from `lamp_base.stl`, watertight; the cap and shade are unchanged. The ring clamps through 10 mm (4 mm top plate + 6 mm centering lip). In the script, set `SOCKET_HOLE = 40.5`.
- Set `TEXTURE = False` for a light, smooth shade.

# Ribbed jar with bayonet lid (`jar_blender.py`)

Open: align the lid ribs with the lug marks, push down, turn **30 deg clockwise** to lock; reverse to open.
Mechanism checked by boolean interference tests: lid drops straight when aligned, turns freely over 30 deg,
hard stop at the end, cannot be lifted once locked. Tune `TWIST_DEG`, `CLEARANCE` for your printer.

# Desk-grommet controller stand with cable compartment (`controller_stand.scad`)

Parametric OpenSCAD model (all sizes at the top of the file). `./make_stand.sh` re-exports STLs + previews.

| Part | STL | Print |
|---|---|---|
| Insert block 43.2 x 39.2 x 50 (goes into the 44 mm desk opening) | `stand_block.stl` | upright, no supports, PETG preferred (clips flex) |
| Top stand 52 x 48 x 68 (sits on the desk, holds the controller) | `stand_top.stl` | upright, no supports (2 short bridges) |
| Cable door 46 x 14 x 2.5 | `stand_door.stl` | outer face on the bed |
| Hinge pin Ø2.5 x 50.3 + head | `stand_pin.stl` | lying on its flat, 100 % infill (print 2) |
| **All parts on one bed** (107 x 97 mm, fits any Creality) | `stand_all_in_one_plate.stl` / `.3mf` | 1 top + 1 block + 1 door + 2 pins, already oriented |

Assembly: door into the front opening, pin from the right side (head side) through wall + door tube,
press into the left wall. Snap the block's neck into the socket under the top (2 clicks), then push
the whole stand into the desk opening until the top sits on the desk; the barbed clips grip the
opening walls (any desk thickness). Cables come up through the block and park in the 3 keyhole
pockets behind the door; they exit through the door's top notches.
Fit checks (boolean): block/top 0 interference when seated, door swings freely 10-100 deg
(latch click at ~5 deg), pin press-fits only in the left wall, clips bite 1.2 mm into a 44 mm opening.

# Football crest keychains, 2 colors (`keychain/make_keychain.py`)

| | CS Sfaxien (`css`) | Club Africain (`ca`) | Brand of Sacrifice, Berserk (`brand`) | Esperance S. de Tunis (`est`) |
|---|---|---|---|---|
| Colors | black base + white relief | red base + white relief | black base + **red** relief | black base + white relief |
| Size | 41.5 x 60.9 x **4.0** mm | 41.9 x 60.9 x **4.2** mm | 32.1 x 59.5 x **4.2** mm | Ø50 crest, 52.4 x 60.9 x **4.2** mm |
| Base / relief | 3.2 mm / 0.8 mm (4 layers) | 3.2 mm / 1.0 mm (5 layers, so the red does not show pink through the white) | 3.2 mm / 1.0 mm | 3.2 mm / 1.0 mm (so the black does not grey the white) |
| Source | `keychain/cs_sfaxien_logo.svg` | `keychain/club_africain_logo.svg` | rebuilt in code from a hand-drawn reference (no SVG) | `keychain/esperance_tunis_logo.ai` (Illustrator 3 vectors) |
| Preview | `images/css_keychain_preview.png` | `images/ca_keychain_preview.png` | `images/brand_keychain_preview.png` | `images/est_keychain_preview.png` |

Each keychain is a colored base with a key-ring tab (4.5 mm hole) and the crest's details raised on top in the second color. The crests sit on their shield plus a 1.2 mm outline.
The Brand is a **cut-out**: the black base follows the symbol (1.5 mm outline), so the triangles inside the diamonds are open, and the ring tab overlaps the tip of the stem for strength.
Regenerate after changing the parameters at the top of the script:
`pip install shapely trimesh svgelements manifold3d mapbox_earcut matplotlib scipy && python3 keychain/make_keychain.py [css|ca|brand|est|est_flat|moon|sleep|mafia|flame|lorenzo|lorenzo_tag|kratos|goku|fcb|liverbird|all]`

Files in `stl/`, `<p>` = `css`, `ca`, `brand` or `est`:

| File | Use |
|---|---|
| `<p>_keychain_2color.3mf` | **Opens already in two colors**: one object with two parts whose filaments are preset for the CFS (**1 = white 1A, 2 = black 1B, 4 = red 1D**). Sync the CFS first so the filament list matches. Otherwise, **One object, two parts** (`black_base`/`red_base` + `white_relief`/`red_relief`). Load it in Creality Print and give each part its own filament. |
| `<p>_keychain_<color>_base.stl` + `<p>_keychain_<color>_relief.stl` | The same two parts as STLs. Select both, drag them in together and answer **Yes** to "load as a single object with multiple parts". |
| `<p>_keychain_single_color.stl` | Everything merged, for a one-color print or a manual filament swap. |

Logo-specific fixes:
- CS Sfaxien: the Arabic text is 0.12 mm thicker per side than in the logo. Otherwise its strokes (about 0.2 mm) would be too thin for a 0.4 mm nozzle.
- Brand of Sacrifice: the drawing is a sketch with stippling, so the symbol is rebuilt from strokes (stem, X, upper arms, lower V) measured on the drawing. The red edges get a seeded "carved" roughness: a small wobble plus chips, at most 0.35 mm deep. The strokes stay about 1.5-2 mm wide; only the pointed tips are thinner. Change `seed` in `roughen()` for a different pattern.
- Esperance: built from the Illustrator file's vector shapes, parsed directly with no tracing, so every edge is exact. It's made black and white: yellow, gold, white and skin become white; black, grey and red become black. So the red stripes show as black stripes and the red crescents merge into the black ring. **The mascot comes from the print-ready STL** `keychain/esperance_tunis_mascot_source.stl` (in inches), whose line-art is drawn for a nozzle. Its raised lines are taken at their own size, with the feet just above "1919", and printed black on the white background, so the face is light and the eyes and smile are dark. There's a 0.6 mm white gap between the hat and the middle stripe. Black gaps narrower than 0.42 mm and white lines narrower than 0.34 mm are widened, each only by what it lacks. The original bottom text is far too condensed to print at 50 mm. So "ESPERANCE SPORTIVE DE TUNIS" is re-lettered in DejaVu Sans Bold (squeezed to 63 % width) along the whole bottom of the ring, 3.1 mm tall.
- Club Africain: the shapes are layered in the same order as the SVG. The stripes are cut to the shield shape (the SVG clip path), and the 8-unit stroke around it becomes a red band. At 50 mm every detail is at least 0.3 mm wide, so nothing is thickened.

## Printing on the Creality K2 SE (Creality Print, PLA, 0.4 nozzle)

Printer profile **Creality K2 SE 0.4 nozzle**. Print flat, logo facing **up**, on the smooth or textured PEI plate. No supports and no brim.

| Setting | Value |
|---|---|
| Process | **0.20 mm Standard**: base = 16 layers, so the color change falls exactly on a layer |
| First layer | 0.20 mm, slow (default) |
| Walls | 3, Arachne wall generator, "Detect thin walls" on |
| Top / bottom layers | 5 / 4 |
| Infill | 25 % gyroid (or 100 % for a very stiff keychain) |
| Outer wall speed | ~120 mm/s (keep "Slow down for small details" on, for the letters) |
| Seam | Aligned or back |
| Ironing (optional) | Top surfaces only. Gives a smoother, glossier white face |
| Temps (generic PLA) | Nozzle 220 °C, bed 55-60 °C (or just use your filament's preset, e.g. Hyper PLA) |
| Plate capacity | About 15 keychains per plate (copy the object and auto-arrange) |

**With a CFS (multicolor):** open `<p>_keychain_2color.3mf`. Set filament 1 = the base color (black/red) and filament 2 = the relief color (white, or red for the Brand). Assign the base part to 1 and the relief part to 2. There is only one color change per plate, so leave purge at default and set the prime tower small (or turn on "flush into infill").

**Without a CFS (one spool, one swap):** slice `<p>_keychain_single_color.stl` and open the preview. Drag the layer slider to **3.40 mm**: this is the first layer that only prints the raised details, and it's the same height for all the keychains. Right-click the **+** and choose **Add pause**. Start with the base color. When the printer pauses, unload, load the relief color, purge until the white comes out clean, then resume.
Keychains that share the same two colors can go on one plate (CS Sfaxien and Esperance = black→white, Club Africain = red→white, Brand = black→red). Otherwise use separate plates, or the CFS with black, red and white.

### Esperance keychain on the K2 SE, step by step (CFS: 1A = white, 1B = black)

1. Creality Print → open `stl/est_keychain_2color.3mf`. Printer **Creality K2 SE 0.4**, process **0.20mm Standard @Creality K2 SE**.
2. Filament panel → sync from the CFS → 1A white Hyper PLA, 1B black Hyper PLA.
3. Object list → right-click `black_base` → *Change filament* → **1B (black)**; right-click `white_relief` → **1A (white)**.
4. Process changes (everything else default):
   - Quality: wall generator **Arachne**, **Detect thin walls** on, seam **Aligned**
   - Strength: **3** walls, top **5** / bottom **4** layers, infill **25 % gyroid**
   - Speed: outer wall **100 mm/s** (fine mascot lines), **Slow down for small details** on
   - Others: **Ironing → Top surfaces** (smooth white face), no supports, no brim
   - Prime tower on (automatic), flush volumes at default or higher: black → white needs a full purge
5. Slice → Preview: black up to **3.20 mm**, white only from **3.40 mm**; the mascot's eyes and the letters should show as separate lines. Send print.
6. Without the CFS: slice `stl/est_keychain_single_color.stl`, add a **pause at 3.40 mm**, start in black, swap to white at the pause.

### Esperance keychain, flat top (`est_flat`, needs the CFS)

Same design, but the surface is **completely flat**: the white is inlaid 1.0 mm deep into a full-height black body (52.4 x 60.9 x 4.2 mm). Checked: the inlay fills the pockets exactly (areas match to 0.04 mm²), and both tops are at 4.2 mm.
Files: `stl/est_flat_keychain_2color.3mf` (parts `black_body` + `white_inlay`), or the two STLs `est_flat_keychain_black_body.stl` + `est_flat_keychain_white_inlay.stl`.
The top 5 layers hold both colors, so the filament changes on every one of those layers. That needs the CFS; a single pause cannot print it.

1. Open `stl/est_flat_keychain_2color.3mf`. Printer **K2 SE 0.4**, process **0.20mm Standard**. Sync the CFS: 1A white, 1B black.
2. Right-click `black_body` → **1B (black)**; right-click `white_inlay` → **1A (white)**.
3. Same process settings as above (Arachne, detect thin walls, 3 walls, top 5 / bottom 4, 25 % gyroid, outer wall 100 mm/s), plus:
   - **Prime tower on.** About 5 layers change color, so 5–6 swaps per plate.
   - Flushing volumes: black → white at least the default. White → black can be lower.
   - **Ironing → Topmost surface**: both colors are ironed in the same plane, which gives a smooth flat face.
4. Slice → Preview: black only up to 3.20 mm. From 3.40 to 4.20 mm, each layer prints black and white side by side. Send print.
5. Tip: print several on one plate. The swaps are per layer, not per keychain, so 10 keychains cost the same purge as one.

**Filament numbers in the 3MF files.** Each part is preset to a filament number: white = 1, black = 2, red = 4. This matches the CFS loaded as 1A white, 1B black, 1D red. If your slots differ, change the part's filament in the object list, or edit `FILAMENT` in `keychain/make_keychain.py` and regenerate. STL files cannot carry color, so use the 3MF.

### Moon keychain (`moon`)

Ø50 mm moon with the sigil, 52.4 x 60.9 x 4.2 mm: 3.2 mm black base, white raised 1.0 mm. Source: `keychain/moon_logo.webp`.
The sigil is drawn inverted in the image: black strokes on the light moon, white strokes where it crosses the dark maria. So it's kept as part of the image, not redrawn. Its 0.7-0.8 mm strokes print as they are.
The moon texture is cleaned to what a 0.4 mm nozzle prints: specks under 0.45 x 0.45 mm and lines thinner than 0.37 mm (either color) are dropped.
Print exactly like the raised Esperance keychain: `stl/moon_keychain_2color.3mf` opens with `black_base` on filament 2 (black) and `white_relief` on filament 1 (white). There's one change, at 3.40 mm.

### Sleep Token keychain (`sleep`), like the mockup

Rebuilt from the mockup photo `keychain/sleep_token_reference.jpg`. **38.7 x 53.7 x 3.6 mm**, with a **2.6 mm black base** and the white raised 1.0 mm (the mockup says ~54 x ~3.5 mm).
- Sigil: traced from its left half and mirrored, so it's exactly symmetric. The right roof runs to the moon's edge like the left one.
- Moon: the left crescent is two fitted circles. The textured moon on the right is traced, with craters kept down to printable size and a 0.6 mm black halo around the sigil.
- Black base: the disc plus a rounded lobe around the hanging spikes, a 1.5 mm outline and the ring tab (4.5 mm hole).

**K2 SE + CFS (1A white, 1B black):**
1. Open `stl/sleep_keychain_2color.3mf`. It's preset with `black_base` on filament 2 (black) and `white_relief` on filament 1 (white). Sync the CFS first.
2. Process **0.20mm Standard @Creality K2 SE**: Arachne walls, "Detect thin walls" on, 3 walls, top 5 / bottom 4 layers, 15-25 % gyroid, no supports, no brim. Ironing is optional (it adds time).
3. Preview: black up to **2.60 mm**, white only from **2.80 mm**. Note the color change is lower than the other keychains (3.40 mm) because the base is thinner. That's one filament change.
4. Without the CFS: slice `stl/sleep_keychain_single_color.stl`, add a **pause at 2.80 mm**, start in black and switch to white.

### Mafia keychain (`mafia`)

Ø50 mm black disc with the gangster bust from `keychain/mafia_reference.jpg`, 52.4 x 60.9 x 4.2 mm: 3.2 mm black base, white raised 1.0 mm.
The grey parts of the picture become the white relief. The figure is centered and scaled to 90 % of the disc, so a black margin stays around it. JPEG specks under 0.45 x 0.45 mm are dropped, and lines or gaps thinner than the nozzle are widened.
Print exactly like the raised Esperance keychain: `stl/mafia_keychain_2color.3mf` is preset with `black_base` on filament 2 and `white_relief` on filament 1. There's one change, at **3.40 mm**. Without the CFS: single-color STL with a pause at 3.40 mm.

### Flame devil keychain (`flame`)

Cut-out keychain from `keychain/flame_devil_reference.jpg`, 36.6 x 59.5 x 4.2 mm. The logo is 50 mm tall and raised 1.0 mm in **red** on a 3.2 mm **black** base that follows its outline (1.5 mm border, gaps between the logo's pieces filled). The ring tab overlaps the tallest flame tip.
`stl/flame_keychain_2color.3mf` is preset with `black_base` on filament 2 (black, 1B) and `red_relief` on filament 4 (red, 1D). There's one change, at **3.40 mm**. Without the CFS: single-color STL with a pause at 3.40 mm (black → red).

### Lorenzo keychain (`lorenzo`)

Ø50 mm black disc with the Lorenzo logo and dragon from `keychain/lorenzo_reference.jpg`, 52.4 x 60.9 x 4.2 mm: 3.2 mm black base, logo raised 1.0 mm in white (44.8 x 9.1 mm). Built with the same helper as the mafia keychain (`light_on_disc`).
`stl/lorenzo_keychain_2color.3mf` is preset with `black_base` on filament 2 (black) and `white_relief` on filament 1 (white). There's one change, at **3.40 mm**. Without the CFS: single-color STL with a pause at 3.40 mm.

### Lorenzo name tag (`lorenzo_tag`)

Name-tag style instead of a disc, **73.5 x 18.0 x 5.2 mm**. The logo is 60 mm wide and raised **2.0 mm** in white, so the letters stand out. It sits on a 3.2 mm black base that follows the letters with a 3 mm rounded border, and the ring hole is on the left end.
`stl/lorenzo_tag_keychain_2color.3mf` is preset with `black_base` on filament 2 and `white_relief` on filament 1. There's one change, at **3.40 mm** (black up to 3.20 mm, white from 3.40 to 5.20 mm). Without the CFS: single-color STL with a pause at 3.40 mm.

### Kratos keychain (`kratos`), 3 colors

Rebuilt from a photo of a printed keychain (`keychain/kratos_reference.webp`), **49.5 x 65.6 x 4.2 mm**: a 3.2 mm **white** base with the **black** line-art and the **red** mark raised 1.0 mm.
- The photo was taken at an angle. An ellipse fitted to the round outline is stretched back to a circle.
- Colors are read against the local white level, so the glare on the right doesn't wash out the black. The print texture's specks are filled.
- The beard tip runs off the photo, so the outline is closed with a short point.

**K2 SE + CFS:** `stl/kratos_keychain_3color.3mf` is preset with `white_base` on filament 1 (white, 1A), `black_relief` on 2 (black, 1B) and `red_relief` on 4 (red, 1D).
White prints up to 3.20 mm. From 3.40 mm, each layer prints black and red, so expect about 5 extra black/red swaps (keep the prime tower on).
Without the CFS: single-color STL, pause at 3.40 mm and switch to black. The mark is then black, so paint it red afterwards, or skip it.

### Goku kanji keychain (`goku`)

Round medallion like the photo, **45 x 53.2 x 4.2 mm**: a 3.2 mm **white** disc and tab with a **black** ring and the kanji 悟 raised 1.0 mm.
The glyph is from the system font WenQuanYi Zen Hei (`fonts-wqy-zenhei`), made bolder by 0.9 mm. Change the character or the sizes in `crest_kanji()`.

**K2 SE + CFS:** `stl/goku_keychain_2color.3mf` is preset with `white_base` on filament 1 (white, 1A) and `black_relief` on 2 (black, 1B): one color change at 3.40 mm.
Without the CFS: single-color STL in white, pause at 3.40 mm and switch to black.

### FC Barcelona keychain (`fcb`)

Line-art crest traced from a photo of a printed one (`keychain/fcb_reference.jpg`), **50 x 55.7 x 4.2 mm**: a 3.2 mm **white** shield and tab with the **black** lines raised 1.0 mm.
The photo's thin hanging loop is replaced by the usual 4.5 mm ring tab, set on the dip of the arched top (`tab_on_outline`). Glints on the textured black outline are kept black; the white areas are the large light regions. The blobby printed "FCB" is redrawn in DejaVu Sans Bold, each letter in its traced box, so the B keeps its holes.

**K2 SE + CFS:** `stl/fcb_keychain_2color.3mf` is preset with `white_base` on filament 1 (white, 1A) and `black_relief` on 2 (black, 1B): one color change at 3.40 mm.
Without the CFS: single-color STL in white, pause at 3.40 mm and switch to black.

### Liver bird keychain (`liverbird`), one color

Red cut-out traced from a photo of a printed one (`keychain/liverbird_reference.jpg`), **46.8 x 73 x 3 mm**, with the 4.5 mm ring tab on the head where the photo's loop was.
The photo shows the darker side walls, so only the bright red top face is kept; glare pits are filled and the edges smoothed. Feather tips are at least 0.84 mm wide.

**K2 SE:** `stl/liverbird_keychain_1color.3mf` (body on filament 4, red, 1D) or `stl/liverbird_keychain_red.stl`. 0.2 mm layers, 3 walls, 15% infill, no supports. Turn on Arachne + "Detect thin walls" for the feather tips.

# Logo to SVG (`svg/raster_to_svg.py`)

Traces a dark logo on a light background into an SVG with a **transparent background**:
`python3 svg/raster_to_svg.py input.jpg output.svg [--color "#000000"] [--invert]`. Use `--invert` for light artwork on a dark background.
It traces the image's anti-aliased edges 4x upsampled, with sub-pixel accuracy, smooths them and simplifies to 0.05 px. Shapes with holes use evenodd, and specks are dropped.
- `svg/al_warsha_logo.svg`: the AL-WARSHA DESIGNS logo from `svg/al_warsha_reference.jpg`, black, 27 outlines, 499 x 238 px viewBox. It scales to any size.

# Wall art: Sons of Anarchy panel (`wallart/make_wallart.py`)

Black cut-out wall panel, **50 cm wide x 61.1 cm tall**, no backlight. The top and bottom frame bars sit 15 mm from the logo (`TOP_GAP`, `BOTTOM_GAP`; set them to `None` for the full 100 cm). The black frame (25 mm wide, 5 mm thick) holds the logo, 44 x 53 cm and 4 mm thick.
The logo's light parts are the plastic: both text banners with the letters cut out, and the reaper. The background is open, so the wall shows through.
- Every piece is bridged to the frame (4 mm bridges), and the big pieces get two bridges each, so the panel is one part.
- Plastic is at least 3 mm wide and holes at least 2 mm. Pieces under 50 mm² (the image's speckles) are dropped.
- It's split into **9 tiles (3 x 3)**, each at most 210 x 213.7 mm, so each fits the K2 SE bed (rows are at most 205 mm plus the dovetail). The column cuts are placed where they cross the least logo.
- The frame has dovetails at every cut (0.15 mm clearance). Logo parts that are cut get glued.
- Files: `stl/wallart_soa_rRcC.stl` (row 1 = top), plus `images/wallart_soa_preview.png` and `images/wallart_soa_tiles.png`. Total about 519 cm³, roughly 450-500 g of PLA.

**Print (K2 SE, black PLA, 0.4 nozzle):** one tile per plate, flat as exported, 0.20 mm Standard, 3 walls, 15 % infill, no supports.
Turn on **Elephant foot compensation** (0.1-0.15) so the dovetails slide in.
**Assemble:** lay all tiles face down on a flat floor. Push the frame dovetails together, then put a drop of CA glue on every cut face (frame and logo) and press 30 s.
Hang it from the top frame bar with 2 nails or picture hooks, or use mounting strips on the back of the frame.
- **Redwood Original version** (`--image wallart/soa_redwood_reference.jpg --name wallart_soa_redwood`): traced from a clean white-on-black picture with the smooth sub-pixel tracer. Same frame and joints, **50 x 54 cm**, **9 tiles** (`stl/wallart_soa_redwood_rRcC.stl`, at most 210 x 190 mm), about 444 cm³ (~400-450 g). It includes the anarchy-symbol ball and the hand.
- **One project file:** `stl/wallart_soa_redwood_project.3mf` holds all 9 tiles, one per plate, with the plates named r1c1 ... r3c3, in black (filament 1). Rebuild it from existing tiles with `python3 wallart/make_wallart.py --name wallart_soa_redwood --pack-only`. A full run makes it automatically.

# Pet statue base (`statue/make_base.py`)

Round black display base like a collectible figure stand: Ø120 x 15 mm, with a rounded edge, a raised top step and a small bottom chamfer.
`python3 statue/make_base.py [diameter]` -> `stl/statue_base.stl`. The pet itself comes from an image-to-3D tool (Creality Print "AI Creation", Meshy, Tripo3D), then it's placed on the step and joined to the base.
Print in black PLA, 0.20 mm, 3 walls, 15 % infill, no supports.

## Stylized dog statue (`statue/make_dog.py`)

A smooth, toy-like figure of a standing dog, modeled on the owner's photos: fluffy chest, floppy ears, the big tail curled over the back. It's built from about 20 blended shapes and meshed with marching cubes. It isn't a photo-real sculpture; for that, use an image-to-3D tool and put the result on the same base.
- `stl/statue_dog_on_base.3mf`: black base (filament 2) + dog (filament 1: load golden or beige PLA). The base is Ø150 mm and the statue 150 x 150 x 116 mm. The dog is 121 x 42 x 102 mm, with its paws 0.6 mm into the base.
- `stl/statue_dog_on_base.stl` (one piece) and `stl/statue_dog.stl` (the dog alone) are also included.
- **Print:** upright, 0.16-0.20 mm layers, 3 walls, 15 % infill, **tree supports** (the belly, chin, ears and tail overhang). With the CFS, the color changes once, where the paws meet the base.

# Arabic calligraphy sign (`sign/make_sign.py`)

White plaque, **160 x 85 x 5 mm**, with the text raised **1 mm in black**, like the AL-WARSHA DESIGNS print:
**إبداعات** large on top, a rule, and **مودعي سجن المرناقية** below.
The Arabic is shaped with HarfBuzz, so the letter forms join correctly, ligatures are used and it reads right to left. Strokes, dots and gaps are kept at 0.4 mm or more.
- `python3 sign/make_sign.py ruqaa` uses **Aref Ruqaa Bold**, traditional Ruqʿah calligraphy (the default choice). `amiri` uses **Amiri Bold**, classic Naskh. Both are free (OFL, licences in `sign/fonts/`).
- Files: `stl/sign_mornaguia_<font>.3mf`, preset with the white plate on filament 1 and the black text on filament 2. Separate STLs and a single-color STL are included too.
- **Print:** flat, 0.20 mm. The color changes once, at **5.20 mm** (white up to 5.0 mm, black above). Without the CFS: single-color STL, pause at 5.20 mm.
- **One line:** `python3 sign/make_sign.py ruqaa --line` puts the whole phrase on one line. The plaque fits the text: **160 x 40 mm** in Ruqaa, 160 x 38 mm in Amiri. Files are `stl/sign_mornaguia_<font>_line.3mf` (plus STLs), with the same colors and the same color change at 5.20 mm.
- **Fixed size:** `python3 sign/make_sign.py ruqaa --size=120x40` makes a **120 x 40 mm** plaque. The text is fitted inside 5 mm margins (110 x 15.8 mm in Ruqaa). Files are `stl/sign_mornaguia_<font>_120x40.3mf` (plus STLs).

# Spiral fluted vase (`vase/make_vase.py`)

A bulb-shaped vase with 32 sharp, folded-paper ribs that twist 110° from bottom to top, and a narrow neck: **12.3 x 12.3 x 20 cm**.
`python3 vase/make_vase.py` -> `stl/vase_spiral.stl`. The profile, number of ribs, rib depth, twist and height are parameters at the top of the file.
**Print in spiral vase mode** (Creality Print: Others → *Spiral vase*). The printer draws only the outer wall in one continuous spiral, with no seam and no top.
- 0.4 mm nozzle; set the **line width to 0.6-0.8 mm** for a stronger wall (or leave 0.45 for a lighter, more translucent look).
- 0.2 mm layers, 3-4 bottom layers, no supports, no brim. Use PLA (matte or silk), or PETG if it will hold water.
- To make it watertight for real flowers, use a 0.8 mm line width, or put a glass or plastic cup inside.
