# Ferdi's: the "toy diner" look

The art direction for Ferdi's (`idle4.html`), tried next to today's look behind `?look=toy`.
Status (2026-12-04): the light, the material, the walls, every floor, the furniture of every room inside the building
(the dining hall, the kitchen, the entrance, the cashier, the office, the staff room, the terrace and the courier bay),
the junk and the bare floor of a room in ruins and the surroundings (the neighbouring buildings, the street, the alley,
the far side of the street and the car park beyond the alley) are built (see "As built" at the end). The characters and their vehicles, the food and the interface art still come from today's kits.
Today's look is Kenney and KayKit kit models at three scales, flat canvas floors, a sun that sits behind the camera
and painted interface art on top: it reads as an asset-kit prototype. The toy look replaces it with one hand-made
miniature: a 1950s family diner built like a soft vinyl toy set, with our own models, surfaces, light and shader.

Without `?look=toy` the game must stay exactly as it is today (same pixels, same cost).

## The five rules

### 1. Palette (locked)

Six colours, each in three values, plus two neutrals. Nothing outside this table reaches the screen through the
world (characters and food keep their own colours until their turn).

| Colour | light | base | dark | Used for |
|---|---|---|---|---|
| cherry | `#e0524a` | `#c8312f` | `#8f1f24` | vinyl seats, counter tops, door, outer wall base, awnings |
| cream | `#fbf3e2` | `#f3e6cf` | `#d9c6a5` | wall caps and upper walls, light floor tiles, enamel |
| mint | `#8fd3c3` | `#5fb7a6` | `#3d8a7c` | wall wainscot, chairs, fridges, window frames |
| wood | `#d18a52` | `#b5693a` | `#7d4526` | plank floors, terrace deck, crates, picture frames |
| chrome | `#e3e8ee` | `#b9c0c8` | `#7c8490` | table bases, trim strips, kitchen steel, stanchions |
| ink | `#4a4856` | `#2b2a33` | (none) | dark floor tiles, rubber, signs; never pure black |
| milk (neutral) | | `#fbf6ea` | | table tops, white tiles, plates |
| stone (neutral) | | `#a39c94` | | grout, concrete, ruins |

Small accents, under 5% of the screen: mustard `#f0b93a` (lamps, bulbs, the mustard bottle), leaf `#5d9f4a` (plants).
Shadows and occlusion are never grey or black: they shift towards lilac (`#8d86c9` over a light surface).

### 2. Shape language

- Every edge is rounded. Bevel radius 0.03 m or more on furniture, 0.06 to 0.1 m on large forms (wall caps, counters).
- Chunky: legs, rims and slabs about 1.5 times as thick as the real thing. Nothing thinner than 0.04 m.
- Simple silhouettes that read at 30 pixels per metre (a phone, zoomed out). Detail that vanishes at that size is
  not modelled.
- Proportions of a toy: slightly squat, soft, friendly. No sharp points, no thin wires.

### 3. One light rig

- One warm key light from the upper left of the screen. Shadows are soft and fall to the right.
- The camera looks from +x +z (yaw 45°, 0.76 rad down), so screen-left is (−x, +z) and screen-right is (+x, −z).
  A key light at about (−15, 30, +21) from its target puts the shadows on the right. Today's sun sits at
  (+16, 34, +19) from the target, which is behind the camera, and that is why the scene looks flat.
- Cool lilac ambient from below, cream from above, a weak cool fill from the right so that no face goes black.
- Baked ambient occlusion in corners, under caps and under furniture. No screen-space AO, no post-processing
  passes: phones cannot afford them.
- The values live in one table, `RIG` in `js/idle4/toy.js`, as [night, day, dusk] per value. By day: key `#ffeedc`
  × 1.1, sky `#f4f4ff` and ground `#b7b0bd` × 2.815, fill `#cfd6ff` × 0.3, background `#9cc3d3`. The key is nearly
  white on purpose: a warm key turns cherry pure red and wood orange. The warmth comes from a warm haze on lit
  faces, the rim sheen and a light vignette.
- The light's direction is fixed all day (the clock changes colours and strengths, not the angle), and the shadow
  map is fixed in the world over the building and the street, so nothing swims when the camera pans. The
  neighbouring buildings cast no shadows.
- At night the rooms are lit by their lamps (a field on the ground, `toyLamps`), warm inside, lilac outside.

### 4. Surfaces

- Every floor has a pattern baked offline from our own procedural shaders (`tools/toylook/`, output in
  `assets/toylook/`).
  Dining hall: black-and-cream checker terrazzo with 1 m tiles, so the 14 × 9 m room holds whole tiles.
- Walls have three bands and a cap: a wainscot up to about half height, a thin trim strip, cream above, and a thick
  rounded cream cap on top. A wall that ends (at a door, at a corner that sticks out) ends in a chunky rounded
  cherry post. The whole building shares one scheme for now: cherry base strip, mint wainscot, chrome trim, cream
  upper band, cream cap. The outside face of the outer walls is cherry below and cream above.
- Flat single-colour planes larger than 2 m² do not exist: a floor has tiles or planks, a wall has bands.

### 5. One material

- Matte, clay-like bodies. Gloss only on chrome and on vinyl, enamel and glazed surfaces.
- Soft stepped lighting (a gentle two-step ramp, not a hard cel edge), coloured shadows, a soft rim sheen on the
  key-light side, baked occlusion from the vertex colours.
- It costs no more than today's `MeshStandardMaterial`.
- The toy look has its own grade (`TOY_GRADE` in `toy.js`, passed to `installGrade` in `js/look.js`): no saturation
  boost, no toe, no S-curve, a late shoulder. A palette colour reaches the screen as the light leaves it: lit faces
  land between the colour's base and light value, shade sides near its dark value shifted lilac. Floors are
  therefore baked in plain palette colours. The measured table is in the look-dev folder (`palette-table.txt`).

## Scene facts

- three.js 0.186.1 from the CDN through the import map in `idle4.html`. No build step, no new dependencies.
- Units are metres. The building is 28 × 23 m (`js/idle4/plan.js`). Dining hall: x 7 to 21, z 8 to 17.
- Characters are 1.6 m tall chibi figures. Table tops are at 0.55 m, seat tops at 0.27 m, counters at 0.7 m.
  A chair stands 0.72 m from its table's centre. Inner walls are 1.5 m high and 0.3 m thick, back and left outer
  walls 2.7 m, front and right outer walls 0.55 m (cut low so that the rooms show).
- Orthographic camera; the view is 24 to 30 m high by default and zooms in to 12 m. A phone shows 30 to 70 device
  pixels per metre.
- The light follows the game clock (`lightTick` in `world.js`): day, dusk, night with lamps and lit windows.
- Quality tiers (`main.js`): low has no shadows and pixel ratio 1, medium is the phone default.

## Contracts between the parts

### The gate

`js/idle4/toy.js` exports `TOY` (true with `?look=toy`). Every change to the existing game code is behind it.

### `js/idle4/toy.js` (the light rig and the material)

These signatures are fixed; other parts call them.

```js
export const TOY;                    // boolean
export const TOY_GRADE;              // the options main.js passes to installGrade (js/look.js)
export function toyMat(color, opts); // cached material for code-built meshes. opts: gloss 0..1, metal, vertexColors
                                     // (rgb colour, a baked occlusion), map, emissive, emissiveIntensity,
                                     // transparent, opacity, side
export function toyMaterial(opts);   // the same, not cached (a floor with its own texture repeat)
export function toyKit();            // the one material of our own kit models
export function toyShadow();         // the material of the baked contact-shadow cards
export function toyBlob(r, strength);// a round contact card for what has none baked (a character, an old kit piece)
export function toyify(root);        // swaps the materials of someone else's kit piece or a character for toy ones
export function toyRig(scene, hemi, sun); // sets up the rig once (key direction, fill, shadow map, lamp field)
export function toyLamps(list);      // the night's lamps: rooms { x0, z0, x1, z1, k } and pools { x, z, r, k }
export function toyTick(day, dusk);  // the clock: lights, sky and the material's uniforms
```

In `world.js`, `M(color, opts)` already returns `toyMat(color, opts)` when `TOY` is on.

### Vertex data of our own geometry (kit models and code-built walls)

- `COLOR_0` is RGBA. `rgb` is the surface colour (authored as an sRGB hex, stored linear). `a` is the baked ambient
  occlusion: 1 is open, 0.35 is the deepest corner. The shader tints occluded areas lilac, so the colour itself
  must not be darkened for occlusion.
- `TEXCOORD_0.x` holds a material id per face as `(id + 0.5) / 16` (the convention of `tools/blender/props.py`
  and `js/city/props.js`). Faces with different ids do not share vertices.
- `TEXCOORD_0.y` is unused (0.5) except on the neighbouring buildings (`block_*` in `outside.glb`), where it holds a
  face's night-light slot as `(k + 0.5) / 16` in Blender's uv (glTF flips it: slot k is row 15 - k of the map): 0 never
  lit (walls, frames), 1 a shop window (always bright), 2 a shop's door (always dim), 3 to 15 a window's slot. The game
  reads it through a 1 × 16 emissive map (`toyOutside` in `world.js`) and deals the window slots out afresh each night
  (`nightWindows`, from the day's number): about four in ten bright, two dim, one a television's mint, the rest dark, so
  a different set of windows is lit every night.

| id | Surface | Look |
|---|---|---|
| 0 | clay | matte, the default |
| 1 | gloss | vinyl, enamel, glazed ceramic, laminate: a broad soft highlight |
| 2 | glass | cool sheen |
| 3 | lamp glass | glows, more at night |
| 5 | chrome | metal with a painted sky-and-floor reflection |
| 7 | foliage | matte with a light top |
| 9 | cloth | soft, velvety rim |
| 10 | emissive | always lit |

### Kit models (`assets/models/diner.glb`, built by `tools/blender/diner.py`)

- Follow `tools/blender/props.py`: metres at the game's scale (no scaling at runtime), glTF +Y up, front +Z, one
  top-level node per model named as the model, origin on the floor at the footprint centre, material `toy`.
- The first set, for the dining hall: `table_round` (milk top with a chrome rim, chrome pedestal; top at 0.55 m,
  0.92 m across), `chair_diner_1` to `chair_diner_4` (the four comfort tiers, from a plain chrome-and-mint chair to
  a plush cherry one; seat top at 0.27 m, the sitter faces +Z), `table_setting` (ketchup, mustard and a napkin
  holder, stands on a table top), `plant_pot` and `plant_pot_flowers`, `pendant_lamp` (hangs from y = 0 downwards;
  origin at the ceiling point), `picture_large`, `picture_medium`, `picture_small` (origin at the back centre, on
  the wall), `waiter_station`.
- The second set, for the kitchen (`assets/models/kitchen.glb`, built by `tools/blender/kitchen.py`, which imports
  `diner.py`'s modelling, occlusion, card and export code): the back row, the prep table, the crates and one cooking
  station per dish, at today's footprints and work heights (the kitchen's work tops are at 0.63 m: today's kit
  counters at the kitchen's scale, kept so nothing moves). `fridge_1` to `fridge_3` (the level variants), `counter`
  and its variants `counter_sink`, `counter_sink_splash`, `counter_rack`, `counter_pot`, `counter_mixer`,
  `counter_board` (1.25 m wide: modules stand 1.26 m apart; flush with the wall 0.63 m behind their centre),
  `wall_cabinet` and `shelf`, `shelf_deco` (on the wall, origin at the back centre; extras `bottom` and `board`: the
  cabinet's bottom and the shelf's board top above the origin), `prep_table`, `prep_table_deco`, `crate_tomatoes`,
  `crate_lettuce`, `crate_onions`, `crate_potatoes`, and `station_<dish>` for burger, hotdog, doner, pizza, noodle,
  fish, sushi, icecream. A station's front (+Z) is the pass side (the side the camera and the guests see; the cook
  works from -Z) and it is placed unturned; its extras `top` (the height its dish's food stands at) and `post` (the
  foot of the post with the dish's picture), in glTF axes.
- The third set, for the entrance and the cashier (`assets/models/front.glb`, built by `tools/blender/front.py`, which
  imports `diner.py`'s and `kitchen.py`'s code the same way), at today's footprints and work heights: `bench`,
  `bench_cushions` (the booth bench for two waiting guests and its level-3 variant; seat tops at 0.27 m, the sitters
  0.4 m either side of the middle, their spots 0.05 m behind it, facing +Z), `host_stand`, `host_stand_3` (top at
  0.85 m, front +Z to the street), `rug`, `rug_stripes` (flat, 7 mm, no card), `menu_stand`, `menu_board` (on the
  wall, origin at the back centre), `plant_flowers_pink`, `_yellow`, `_white`, `_red`, `_blue` (the plain plant is the
  dining kit's `plant_pot`), `cash_counter`, `cash_counter_3`, `cash_counter_end`, `register`, `condiments`,
  `cake_case`, `cake`, `cake_birthday`, `cake_dome`, `queue_post`, `queue_post_3`.
  The cash counter's three models are modules of one run, 1.35 m long and 0.9 m deep (the milk top at 0.62 m): their
  origin is the middle of their slot (extras `run`: the slot's x range), not of what touches the floor, so they butt
  on each other; their contact cards run along the front and the back, are open at the module's ends and under the
  counter, and are baked with the neighbours in place, so the run's shadow has no seams. `cake_case` carries the extra
  `plate` (the height of its cake stand's top, where the cakes and the dome stand). `cake_dome` is glass (id 2) and
  has no card: the game draws it with a see-through material of its own (the kit material is opaque).
- The fourth set, for the office, the staff room, the terrace and the courier bay (`assets/models/rooms.glb`, built by
  `tools/blender/rooms.py`, which imports `diner.py`'s, `kitchen.py`'s and `front.py`'s code the same way), at today's
  footprints and heights. What the other kits have is reused by the game, not modelled again: the dining kit's
  `plant_pot` and `picture_large`, the kitchen's `counter` and `shelf` (the bay's bag counter, the staff room's coffee
  counter), the front kit's `bench` and `bench_cushions` (the staff room's sofa). The office: `desk_sheet` (level 0),
  `office_desk` (extras `top`: 0.87 m), `desk_chair` (its seat at 0.47 m: world.js seats a member of staff at H.seat +
  0.2; the owner faces +Z), `bookcase`, `bookcase_full`, `portrait_frame` (on the wall, origin at its back centre;
  extras `frame`: the frame's centre over the origin, `opening`: 0.925 m, so the edge of the game's own 0.95 m portrait
  plane, 0.02 m out from the wall, hides under the moulding), `safe`, `floor_lamp`, `rug_oval_2` to `_5` (flat, 7 mm, no
  card), `armchair`, `low_table`, `tv_console`. The staff room: `locker`, `locker_3` (0.47 x 0.4 m in their 0.52 m slots,
  1.35 m tall, the back 0.2 m behind the origin), `table_wood` (top 0.55 m; also the terrace's, `table_wood_4` its
  enamel-topped level-4 variant), `chair_bistro`, `chair_bistro_2`, `chair_bistro_3` (seat 0.27 m, the sitter faces +Z;
  the staff room's and, as the parasols' tiers, the terrace's), `mug`, `coffee_machine` (both stand on a top: origin at
  the top), `coat_rack_uniforms`, `rug_staff`, `tv_cabinet`. The terrace: `parasol`, `parasol_3` (they stand on a table
  top, origin there, and have no card: the canopy's real shadow and the table's card do that; extras `radius`, `top`),
  `hedge`, `hedge_flowers` (1.6 x 0.42 m planter boxes), `light_post` (extras `hook`: 2.62 m), `string_lights` (hangs
  from its two ends: the cable's top at y = 0 where it is hooked, extras `hook`: -0.02, the origin midway between the
  posts, 16 m apart; `bulbs_at`: each bulb's centre, for the glow at night; its lowest bulb 1.9 m over the deck). The bay: `delivery_sign` (on the wall; extras `bottom`), `app_stand`, `tyres`, `tool_chest`,
  `coat_rack_helmets`, `hazard_stripe` (flat).
- The fifth set, the surroundings and the junk of a room in ruins (`assets/models/outside.glb`, built by
  `tools/blender/outside.py`, which imports the other kits' code the same way), at today's places, footprints and
  heights (`world.js` `buildOutside`, `ruins`). The neighbours `block_1` to `block_7` (today's seven boxes in the order
  `nb()` places them): origin on the ground at today's box centre, front +Z, today's w x d, the body to today's height h
  and a parapet to h + 0.3 (today's roof slab); only the faces the camera can see (the front, the +x side, the roof) and
  windows only where nothing nearer hides them; night-light slots in `TEXCOORD_0.y` (above). The street: `tree`,
  `tree_round`, `tree_slim` (a crown of soft clumps on a sturdy trunk in a grated pit; the crown 0.75 m out from the trunk
  is 1.85 m up or more: couriers ride past the tree at x 36 0.8 m off its trunk), `street_lamp` (extras `head`: the lamp
  glass's centre), `curb` (a 10 m module, origin at the asphalt's level under its middle, extras `run`), `lane_dash`,
  `manhole` (flat, no card), `hydrant`, `bench_street`, `bin_street`, `bike_rack`, `deli_planter`. The alley: `low_wall`
  (a 2 m module, extras `run`), `low_wall_end` (with the pier at the street end), `dumpster`. The edges of the picture:
  `garden_wall` (a 5 m module of a low wall with a clipped hedge on it and a pier at its -x end, only its front and top
  built, extras `run`), `car`, `car_2` (parked, 3.9 x 1.8 m, nose to +Z), `parking_sign`. The ruins: `junk_plank`, `junk_plank_2` (1 m long, no card: the game stretches them and lays them tilted),
  `junk_crate`, `junk_box`, `junk_box_open` (at size 1: the game scales them by today's 0.45 to 0.8), `junk_heap`,
  `junk_weeds` (no card), `junk_tape` (1 m, no card, origin at its middle). Long pieces (the neighbours whose foot is
  seen, the curb, the low wall) have strips instead of the round card: rows out from the foot at fixed strengths, as the
  walls' floor strips, open at a module's ends so the run's strip has no seams.
- Under each model a contact-shadow card: a second primitive or child mesh with a material named `toy_shadow`,
  flat on the floor at y = 0.012, `COLOR_0.rgb` white and `COLOR_0.a` the shadow strength (0 at the rim, at most 0.5
  under the model), baked from the model's own occlusion of the floor. A card is a fan of about 50 triangles: its
  softness comes from the vertex strengths (the card shader eases them out), not from its triangle count.

### Baked surfaces (`assets/toylook/`, built by `tools/toylook/`)

- Tileable `.webp` colour textures, sRGB, mip-friendly (no detail that shimmers when minified).
- `assets/toylook/surfaces.json` lists them as `{ "<name>": { "file": "<name>.webp", "metres": [w, d] } }`, where
  `metres` is the world size of one repeat. Room floors are laid from the room's corner, so tile sizes divide 1 m.
  `world.js` also passes an optional `gloss` per surface to the floor material; the bake's `encode.py` does not
  keep unknown keys yet, so a rebake would drop it.
- Rebuild with `node tools/toylook/bake.mjs [name ...] [--ss N] [--sheet <png>]`. No grit finer than a centimetre:
  it shimmers at 30 to 70 pixels per metre.

| name | Surface | Where |
|---|---|---|
| `checker` | ink and cream terrazzo checker, 1 m tiles | dining hall |
| `tile` | milk-white glazed tiles, 0.5 m, stone grout | kitchen |
| `terrazzo` | cream terrazzo slabs, 1 m, thin brass-coloured joints | entrance, cashier |
| `planks` | warm wood planks | staff room |
| `deck` | wide weathered deck boards with gaps | terrace |
| `carpet` | cherry carpet with a soft woven pattern | office |
| `pavers` | cream and stone pavement slabs, 1 m | around the building |
| `asphalt` | ink asphalt, fine speckle | the street |
| `screed` | bare cement screed, 2 m saw-cut joints, damp and dusty patches, cracks, stains, plaster splashes (an 8 m repeat) | every room at level 0, cleared out or not |
| `concrete` | quiet warm-grey sawn concrete slabs, 2 m, faint oil spots | the car park beyond the alley |
| `gravel` | raked cream and stone gravel, pebbles 1.5 to 3 cm | the little park across the street |

### Walls (`js/idle4/toywalls.js`)

`buildWalls()` in `world.js` hands over to `buildToyWalls(ctx)` when `TOY` is on, with
`ctx = { g, SEGS, WALL, H, FACADE, styleOf, lvNow, shopMat, winMat }`. It is called again whenever a room changes
level. `toywalls.js` is a dynamic import, loaded only under the flag.

## Looking at it

The standard screenshot (every room built up, a calm morning, interface hidden):

```
shot.sh <outdir> [look=toy|old] [hour=10.67] [focus=''|dining|kitchen|…] [zoom=14] [VW=1280] [VH=900] [extra-js-file]
```

It writes `<outdir>/idle4-0.png` in about a minute and can run several times in parallel. The script and the
reference pictures (the target painting, today's game from the same camera, the light test) are in the look-dev
scratch folder named in each task.

## As built (2026-12-04)

### What the game does under `?look=toy`

- `world.js` loads the kits `diner`, `kitchen`, `front`, `rooms` and `outside`, `surfaces.json`, the floor textures and
  `toywalls.js` with the other kits, before the first frame. Without the flag none of them is requested; the only extra
  file is `toy.js` (the gate).
- Floors: every room and the outside ground use the baked surfaces. Room floors start at the room's front-left
  corner, outside planes at world (0, 0). One texture upload per surface.
- Walls: four meshes for the whole building (body, terrace glass, shop glass, occlusion strips on the floor).
  Bands on walls of 1.5 m and more: cherry gloss base to 0.12 m, mint wainscot to 0.86, chrome trim to 0.92, cream
  above. Low walls: cherry to 0.09, mint to 0.40, chrome to 0.45, cream above. Cap 0.42 m wide, 0.13 m above the
  wall, radius 0.06. Door posts 0.22 × 0.38 m, corner posts 0.5 m with a cream knob. The pass has a cherry gloss top
  0.62 m deep.
- Dining hall: `table_round` and the four `chair_diner_N` comfort tiers replace today's table and chair at every
  level (if the kit fails to load, today's furniture is used). Plants from level 2, flowering ones from 3, pictures
  from 2 on the left wall only (the camera never sees the right wall's face), the `waiter_station` from 3 at the
  end of the pass, three pendant lamps from 4.
- Kitchen: the kitchen kit replaces today's back row, prep table, crates and stations at every level, at today's
  places (if the kit fails to load, today's pieces are used). By level: one fridge (`fridge_1`), the counter run with
  the sink, the shelf, two crates and the plain prep table at 1; a second fridge, the sink's splash, the board and
  rack counters, a third crate and the decorated prep table at 2; the decorated fridge, the mixer counter, the
  decorated shelf, the fourth crate, the pot counter and two wall cabinets at 3; both fridges decorated at 4 (5 as
  4). The back row never moves or pops, so it is merged into one mesh per material (the body, the cards), once per
  level and cached: two draws for all of it. The stations stay separate (they pop in when built): `station_<dish>`
  with the food kit's props on it at the model's `top` and the dish's picture post at `post`. The courier bay's
  counter is the kit's `counter`, its shelf the kit's `shelf`, hung as in the kitchen (board at 1.32 m). The dish
  pictures share one plane and one material per dish (today's code makes new ones at every rebuild of the kitchen,
  which is every upgrade bought in it).
- Entrance and cashier: the front kit replaces everything today's `FURNISH.entrance` and `FURNISH.cashier` place, at
  every level and item count, at today's places and footprints (if the kit fails to load, today's pieces are used; the
  floor plan and the sim are untouched). Entrance: a booth bench where each of today's sofas stands (`bench:N`, popping
  in when bought; `bench_cushions` from level 3), the host stand (`host_stand_3` from 3), the rug (`rug_stripes` from
  2), the menu stand by the door, the menu board in the band of the wall facing the terrace (as today: the camera
  never sees that face), the plants (`plant:N`; flowering from decor 2 in today's five colours as the palette has
  them: pink → cherry_lt, yellow → mustard, white → milk, red → cherry, purple → mint_lt, `_blue`: the palette has no
  purple). Cashier: the counter's four modules along z, turned so their front faces the guests (`cash_counter_3`
  second from the far end from level 3, `cash_counter_end` at the end the camera sees), the registers on it
  (`reg:N`), `condiments` from level 2, the cake case for the upsell (`cakes`: `cake_case` on its own feet where today's
  glass box floats at the counter's end, `cake`, `cake_birthday` from 5, `cake_dome` see-through, no shadow), the
  queue's posts (`queue_post_3` from 3; no rope: the walks into the line cross between the posts), the plant. What
  never moves or pops (host stand, rug, menus; the counter, condiments, posts and the cashier's plant) is merged per
  room and level into one mesh per material, as the kitchen's back row. A guest on a waiting bench hides their blob,
  as on a dining chair (the bench has its own card). Today's flowering plants made new sphere geometries at every
  rebuild of these rooms (a few hundred over some level changes); under the flag nothing is made per rebuild.
- The office, the staff room, the terrace and the courier bay: the rooms kit and the other kits' pieces it reuses
  replace everything today's `FURNISH.office`, `.staff`, `.terrace` and `.bay` place, at every level and item count, at
  today's places and footprints (if one of the four kits fails to load, today's pieces are used in all four rooms; the
  floor plan and the sim are untouched). The office: the dust-sheeted desk at level 0; the desk with the computer, the
  owner's chair, the bookcase (full from level 2), the gold frame round today's portrait plane (made once now, not at
  every rebuild), the safe, the standing lamp, the plant; the oval rug of each level from 2, the armchair and the low
  table from 3, the television from 4. The staff room: a locker per slot bought (`locker_3` from level 3), the wooden
  table with three bistro chairs and a mug, the coffee counter and its machines (`coffee`: the first, the second from 5),
  the uniform rack (`rack`), the plant; the sofa (`bench`, cushioned from 4), its rug and the picture from 2, the
  television from 3. The terrace: per table (`table:N`) a wooden table (enamel-topped from level 4), two bistro chairs
  by today's parasol steps (the top two steps as one) and a parasol (`parasol_3` from level 3); the hedges along the
  street and the alley (in bloom from 3); the posts and the string lights from 2 (the right post stands in the alley's
  planter, as today's pole). The bay: the bag counter and its shelf, the sign, the app's kiosk (its screen turned to the
  room: ry pi/2 - 0.4 instead of today's + 0.4), the tyres, the hazard stripe; the tool chest from 2, the helmet rack from
  3. What never moves or pops is merged per room and level (two draws a room). The terrace's table sets pop in when
  bought, so each stays a group of its own, holding the two merged meshes (body, cards) of its kind of set (`level:tier`,
  cached): two draws a table. The lockers, the coffee machines and the uniform rack stay pieces of their own (they pop).
  At night the lamp field also has pools under the string lights and the office's standing lamp. The string lights are a
  merged mesh of their own, out of the shadow pass (their cable's shadow read as a crack across the deck), and their
  bulbs glow at night (below).
- The surroundings (`toyOutside`, if the `outside` kit fails to load today's pieces are used): the seven neighbours at
  today's places, each a mesh of its own (culled when off screen), out of the shadow pass as today's boxes, in a material
  of their own (the kit material with a 1 × 16 emissive map read through `TEXCOORD_0.y`; `lightTick` raises its strength
  from dusk, and `nightWindows` deals the windows' slots out afresh each night: about four in ten windows bright, two
  dim, one a television's mint, the rest dark, a different set every night). On the pavement at today's places: the
  four trees (`tree_round` at x -6 and 36, `tree` at 9, the narrow `tree_slim` at 24.5 in front of the terrace), the
  three street lamps (their light on the ground from the `head` extra, `streetLamps`), the curb (seven modules), the
  centre line's dashes; a hydrant, a bench and a bin between the terrace's lamp and tree, the bike rack left of the door,
  two planters in front of the neighbour's deli, two manhole covers in the street (clear of the door, the line on the
  pavement at z 24.7, the van's stop at x 12.5, the motors' way out of the alley). The alley: the low wall (eleven
  modules), the dumpster. All of that but the neighbours is merged into one mesh per material (two draws, in the shadow
  pass). The ground round the block is the baked pavers (today's plain plane).
  The car park beyond the alley (the workshop's, x 32.75 to 46.25, z 1 to 21.4: the baked `concrete` on a plane of its
  own): two rows of bays 2.6 m wide (the centre line's dash stretched into bay lines), the aisle and the way in from the
  street between them, an apron before the workshop's doors, two parked cars (`car` nose to the alley wall in the bay the
  full view shows, `car_2` in the far row), the sign at the way in, a garden wall either side of it along the pavement.
  Merged into one mesh per material (two draws, out of the shadow pass: the shadow map ends at x 33). Nothing of it
  stands taller than 2.2 m, all of it right of the alley's wall: it hides neither the rooms nor the motors' way.
  The far side of the street (z 36.1 to 40.4 and beyond): its curb (the near one's modules turned round), a garden wall
  with a hedge on it along the pavement's back, a bench and a bin facing the street; beyond the wall a little park of
  raked `gravel` (a plane of its own) with two staggered rows of trees (nine, clear of the truck's stop at x 8 from this
  camera) and three benches. Merged into one mesh per material, out of the shadow pass, and drawn only when the camera
  reaches across the street (`farTick` in `applyCam`: whether one of two boxes round it is in the picture, tested exactly:
  under an orthographic camera a box's image is the sum of its three edges' images; its long strip's bounding sphere
  would draw it in every view, the full view and the phone's among them, where none of it shows).
- The ruins (`ruins`, every room at level 0 while it is not cleared out): today's planks, crate-or-box (by today's
  rule), dust heaps, the terrace's weeds and the tape across a door, each a piece of the kit at today's place and size
  (planks stretched, crates and boxes scaled, the tape stretched to the door): each stays a piece of its own (`junk`: the
  clear-out flings them one by one). Nothing is made per rebuild (today's dust heaps made new sphere geometries). The
  floor of every room at level 0, cleared out or not, is the baked `screed` (bare cement, its joints, cracks and stains):
  the room reads as not done up yet, with or without its junk, and in the toy look's own surfaces.
- The night's glow (`glow`): the street lamps' heads, the alley's lamp over the back door and the terrace's bulbs get a
  soft disc facing the camera (it never turns), added on top (MeshBasic, additive, not tone mapped), faded in with the
  night and hidden by day: one mesh per group of lamps (three draws at night, none by day). The alley's lamp also lights
  the ground (a pool in the lamp field).
- Characters and motors carry a `toyBlob()`. A character's blob is hidden while they sit on a kit chair or a kit bench
  (the dining hall's, the entrance's, the terrace's, the owner's desk chair). Today's room-glow planes and lamp pools are
  hidden: the lamps light the rooms themselves.

### The kit as built (`tools/blender/diner_build.sh` rebuilds and checks it, about 3 minutes)

| model | size x, y, z (m) | triangles + card |
|---|---|---|
| `table_round` | 0.91, 0.55, 0.91 | 684 + 50 |
| `chair_diner_1` (thin, matte mint) | 0.50, 0.69, 0.49 | 448 + 50 |
| `chair_diner_2` (glossy mint vinyl) | 0.51, 0.84, 0.54 | 714 + 50 |
| `chair_diner_3` (cream shell back) | 0.54, 0.93, 0.57 | 796 + 50 |
| `chair_diner_4` (plush cherry, cream piping) | 0.57, 0.79, 0.64 | 856 + 50 |
| `table_setting` | 0.08, 0.18, 0.31 | 378 + 50 |
| `plant_pot` | 0.61, 0.95, 0.59 | 506 + 50 |
| `plant_pot_flowers` | 0.47, 0.62, 0.45 | 573 + 50 |
| `pendant_lamp` (hangs 0.72 m, lamp-glass shade) | 0.40, 0.72, 0.40 | 384 |
| `picture_large`, `_medium`, `_small` | 0.74 × 0.52, 0.40 × 0.50, 0.36 × 0.36 | about 360 each |
| `waiter_station` (counter at 0.70) | 1.05, 0.96, 0.57 | 1130 + 60 |

A floor piece is one mesh with two primitives: `toy`, then `toy_shadow`. A picture's origin is the centre of its
back. The pictures fit the 0.55 m cream band of a 1.5 m wall.

### The kitchen kit as built (`tools/blender/kitchen_build.sh` rebuilds, checks and renders it, about 5 minutes)

Cream gloss bodies on an ink plinth, chrome trim and handles, cherry laminate tops with a chrome edge on the back row,
steel tops on the stations, mint fridges, wooden crates; boards and the pizza peel in pale `cream_dk` (in `wood_lt`
they read orange). 18.5k triangles for all 27 models, 189 KB.

| model | size x, y, z (m) | triangles + card |
|---|---|---|
| `fridge_1` (one door) | 1.20, 1.57, 1.29 | 248 + 50 |
| `fridge_2` (freezer over fridge, cherry badge) | 1.20, 1.57, 1.29 | 332 + 50 |
| `fridge_3` (the same, a bread bin, a canister, milk on top, a note) | 1.20, 1.80, 1.29 | 696 + 50 |
| `counter` (two drawers, two doors, top at 0.63) | 1.25, 0.63, 1.28 | 478 + 50 |
| `counter_sink` (chrome sink, gooseneck tap) | 1.25, 0.95, 1.28 | 732 + 50 |
| `counter_sink_splash` (+ a milk-tile splash) | 1.25, 1.05, 1.28 | 840 + 50 |
| `counter_rack` (a dish rack of plates) | 1.25, 0.90, 1.28 | 890 + 50 |
| `counter_pot` (a stock pot) | 1.25, 1.00, 1.28 | 896 + 50 |
| `counter_mixer` (a cherry stand mixer, canisters) | 1.25, 1.02, 1.28 | 1040 + 50 |
| `counter_board` (a cutting board, knife, tomatoes, lettuce, jars) | 1.25, 0.86, 1.28 | 940 + 50 |
| `wall_cabinet` (mint doors, a light strip under it) | 1.22, 1.02, 0.47 | 288 |
| `shelf`, `shelf_deco` (kitchen roll, jars; + books, herbs) | 1.20, 0.54, 0.30 | 456, 774 |
| `prep_table`, `prep_table_deco` (steel, a butcher block) | 1.91, 0.67 / 0.86, 1.27 | 396, 962 + 60 |
| `crate_tomatoes`, `_lettuce`, `_onions`, `_potatoes` | 0.64, 0.37 to 0.41, 0.64 | 454 to 524 + 50 |
| `station_burger` (griddle, guards, cloche; food at 0.70) | 1.29, 0.86, 1.27 | 732 + 60 |
| `station_hotdog` (rollers between cherry cheeks; 0.79) | 1.29, 0.85, 1.27 | 932 + 60 |
| `station_doner` (layered cone, ink heater with glowing bars; 0.63) | 1.29, 1.50, 1.27 | 856 + 60 |
| `station_pizza` (cherry dome, cream arch, flue, peel; 0.65) | 1.29, 1.55, 1.27 | 936 + 60 |
| `station_noodle` (wok burner, flame ring, swing tap, sauces; 0.77) | 1.29, 1.13, 1.27 | 934 + 60 |
| `station_fish` (fryer of golden oil, two baskets, tray; 0.66) | 1.29, 1.01, 1.27 | 654 + 60 |
| `station_sushi` (open steel table, ink lacquer top, rice tub; 0.665) | 1.22, 0.82, 1.22 | 628 + 60 |
| `station_icecream` (mint chest of six tubs, cone shelf; 0.86) | 1.24, 0.86, 1.24 | 850 + 60 |

The station bases are cream cabinets with a steel top at 0.63 m and a door on the side the camera sees. Behind the
pass (its top at 0.77 m) the camera sees only their tops, their +x side and what stands up over the pass, so each
station is told apart by its top: the burger's ink griddle, the hot dog's cherry roller cheeks, the doner's cone, the
pizza's cherry dome, the wok's flame ring and tap, the fryer's golden oil, the sushi bar's dark top, the ice-cream
tubs. `tools/blender/diner_check.py --kit kitchen` checks the back row against its 1.26 m module and the wall, the
counters' cherry top at 0.63 m, the fridges' 1.575 m, the wall pieces' extras, the prep table's and the crates'
footprints, each station within 1.33 x 1.29 m (clear of its neighbours and the pass) and its post's line clear of the
model.

### The front-of-house kit as built (`tools/blender/front_build.sh` rebuilds, checks and renders it, about 4 minutes)

Booth benches with a wooden body and arms, mint vinyl seats and cream vinyl backs under a chrome rail; a cream host
podium with a mint panel and a wooden top; a mint rug with a cream border and a cherry line; a cash counter swept from
one cross-section (ink kick, mint front, chrome trim, cream band, chrome edge, milk top: one segment along its length,
so a module is cheap) with cream stiles where the modules meet and a rounded end; mint registers with a chrome crest;
chrome posts. Cherry only as accents (badges, buttons, a cushion, knobs, the rug's line, the posts' knobs at level 3).
7.7k triangles (and 0.85k in cards) for all 24 models, 107 KB. The level variants share their code (the same
body, more on it).

| model | size x, y, z (m) | triangles + card |
|---|---|---|
| `bench` (wooden booth, mint seats, cream backs, chrome rail) | 1.50, 0.93, 0.84 | 702 + 60 |
| `bench_cushions` (+ buttoned backs, a cherry velvet cushion between the sitters) | 1.50, 0.93, 0.84 | 824 + 60 |
| `host_stand` (cream podium, mint panel, chrome band, wooden top, the book) | 0.80, 0.88, 0.56 | 448 + 50 |
| `host_stand_3` (+ a cherry badge, a reading lamp in lamp glass, a bell) | 0.80, 1.17, 0.56 | 616 + 50 |
| `rug` (mint field, cream border, cherry line, a lighter middle and a medallion) | 2.60, 0.01, 3.60 | 270 |
| `rug_stripes` (cream stripes across the field) | 2.60, 0.01, 3.60 | 284 |
| `menu_stand` (A-frame: wood, an ink board, a cherry header, chalk lines) | 0.48, 0.82, 0.37 | 236 + 40 |
| `menu_board` (wooden frame, ink board, header, lines) | 0.72, 0.50, 0.05 | 166 |
| `plant_flowers_<colour>` (cream pot, mint rim, a bush, seven blossoms) | 0.48, 0.80, 0.48 | 463 + 50 |
| `cash_counter` (one module; flat cap at its +x end) | 1.35, 0.62, 0.90 | 126 + 32 |
| `cash_counter_3` (+ a cherry badge, a chrome bell, a tip jar) | 1.35, 0.78, 0.90 | 270 + 32 |
| `cash_counter_end` (rounded off at -x) | 1.35, 0.62, 0.90 | 276 + 56 |
| `register` (cream drawer, mint body sloping to the keys, chrome crest, lit amount) | 0.42, 0.37, 0.38 | 218 + 30 |
| `condiments` (ketchup, mustard) | 0.08, 0.18, 0.21 | 132 + 30 |
| `cake_case` (pedestal in the counter's colours, a cake stand on it; plate at 0.71) | 0.66, 0.71, 0.56 | 274 + 50 |
| `cake`, `cake_birthday` (frosted, a jam stripe; two tiers and two candles) | 0.25, 0.17 / 0.28, 0.26 | 108, 170 + 30 |
| `cake_dome` (glass bell with a knob) | 0.32, 0.37, 0.34 | 110 |
| `queue_post`, `queue_post_3` (ink foot; cherry-ringed foot and knob) | 0.20 to 0.22, 0.92 / 0.96 | 66, 74 + 25 |

`tools/blender/diner_check.py --kit front` checks the benches' seats at 0.27 m and their backs behind the sitters, the
host stand's top at 0.85 m, the rug's 2.6 x 3.6 m and its thinness, the plants within 0.5 m, the counter modules filling
their slot (flush at both ends, 0.9 m deep, the milk top at 0.62 m) with their cards open only at the ends and under the
counter, the level-3 module's things clear of the registers' places, the register's, condiments' and cake case's
footprints, the case's `plate`, the cakes inside the dome at every radius, the dome glass only and without a card.
`tools/blender/diner_render.py --kit front --sets` renders the cashier at level 3 and the entrance at its top level as
the game lays them out.

### The back rooms' kit as built (`tools/blender/rooms_build.sh` rebuilds, checks and renders it, about 6 minutes)

The office is the building's one darker, richer room: wood and brown leather on the cherry carpet, mustard for the brass
and the gold (the frame, the lamps, the armchair's velvet), the rugs in the room's colours. The staff room is mint, wood
and cream (mint lockers, a wooden table, chunky mint bistro chairs). The terrace is leaf and cream under the parasols,
wood and mint below them. The bay is cream and chrome round a cherry sign and a cherry tool chest (cherry stays an
accent outside the office). 39 models, 15.8k triangles (and 1.35k in cards), 195 KB. The pieces the camera never sees
(both televisions and the tyres stand behind walls from this camera) are kept plain. The terrace's and the staff room's
chairs are the bistro chairs, not the dining kit's: up to eighteen stand on the terrace, and the dining chairs cost 450 to
800 triangles each.

| model | size x, y, z (m) | triangles + card |
|---|---|---|
| `desk_sheet` (level 0: folds round the hem, the computer a lump under it, a box on it) | 2.01, 1.13, 1.07 | 506 + 60 |
| `office_desk` (wooden pedestals, a leather blotter, a cream computer, keyboard, mug, banker's lamp, name plate) | 1.68, 1.24, 0.90 | 1177 + 60 |
| `desk_chair` (ink five-star foot, chrome column and arms, buttoned brown leather; seat 0.47) | 0.63, 1.18, 0.66 | 662 + 50 |
| `bookcase` (a cupboard, three shelves half full of books) | 1.84, 1.82, 0.62 | 934 + 60 |
| `bookcase_full` (every shelf full, books lying on top, a brass cup) | 1.84, 2.05, 0.62 | 1339 + 60 |
| `portrait_frame` (a mustard moulding round a 0.925 m opening, a picture light, a plaque) | 1.10, 1.34, 0.18 | 394 |
| `safe` (ink, a brass line round the door, chrome dial and wheel, brass hinges) | 0.60, 0.80, 0.73 | 325 + 50 |
| `floor_lamp` (dark foot, chrome stem, a cream drum shade of lamp glass) | 0.40, 1.34, 0.40 | 238 + 50 |
| `rug_oval_2` (wood border, cream), `_3` (cream, mustard, mint), `_4` (mustard, cream, cherry), `_5` (mustard, cream, cherry) | 3.50, 0.01, 2.70 | 194 to 306 |
| `armchair` (mustard velvet club chair, a cherry cushion) | 1.00, 0.70, 0.88 | 618 + 60 |
| `low_table` (wood on splayed legs, two magazines; top 0.28) | 0.80, 0.30, 0.50 | 232 + 50 |
| `tv_console` (a 50s set on legs, its screen of lamp glass) | 0.94, 0.70, 0.59 | 248 + 50 |
| `locker`, `locker_3` (mint enamel; a cream door, chrome vents, a name card, a brass plate) | 0.47, 1.35, 0.45 | 222, 288 + 40 |
| `table_wood`, `table_wood_4` (round, a dark rim; a milk enamel top in a mint rim) | 0.87, 0.55, 0.87 | 352 + 50 |
| `chair_bistro`, `_2`, `_3` (chunky mint enamel: tube legs, a thick seat pan, a wide bent back band; + a leaf cushion; + a cream back cushion) | 0.47, 0.63, 0.49 | 288, 354, 430 + 40 |
| `mug` | 0.13, 0.09, 0.08 | 127 + 30 |
| `coffee_machine` (mint body, chrome dome, brass finial, two cups) | 0.40, 0.46, 0.50 | 307 + 40 |
| `coat_rack_uniforms` (a cream jacket, a mint apron, a cap) | 0.56, 1.96, 0.56 | 378 + 50 |
| `rug_staff` (cream, a mint border, a wood line) | 1.80, 0.01, 2.70 | 130 |
| `tv_cabinet` (a wooden sideboard with mint doors, the set on it) | 0.94, 1.11, 0.61 | 390 + 50 |
| `parasol`, `parasol_3` (ten leaf and cream gores; + a scalloped valance, a brass finial) | 1.92, 2.13, 1.83 | 152, 232 |
| `hedge`, `hedge_flowers` (a wooden planter, a pill of leaves; + six blossoms) | 1.60, 0.75 / 0.77, 0.42 | 192, 282 + 40 |
| `light_post` (stone foot, wooden post, chrome cap) | 0.22, 2.73, 0.22 | 160 + 40 |
| `string_lights` (16 m of thin wood_dk cable sagging 0.42 m, eighteen round 20 cm bulbs of lamp glass, warm white and mustard by turns, on ink_lt sockets, mint and cream pennants between them) | 15.90, 0.72, 0.19 | 1083 |
| `delivery_sign` (a cherry board, a cream line, DELIVERY in raised cream strokes) | 2.40, 0.60, 0.07 | 554 |
| `app_stand` (mint column, cream top at 0.72, a tablet of mint lamp glass with a cherry map pin) | 0.50, 1.12, 0.42 | 368 + 50 |
| `tyres` | 0.61, 0.55, 0.64 | 280 + 50 |
| `tool_chest` (cherry, chrome bars, a wooden top at 0.55, an ink toolbox) | 1.10, 0.70, 0.58 | 580 + 60 |
| `coat_rack_helmets` (a cherry and a mint helmet, a courier's jacket) | 0.61, 1.85, 0.66 | 438 + 50 |
| `hazard_stripe` (mustard bars across an ink strip) | 0.40, 0.01, 2.40 | 52 |

`tools/blender/diner_check.py --kit rooms` checks the desk's top at 0.87 m, the owner's seat at 0.47 m and the backs
behind the sitters, the bookcases' 1.82 m, the frame's 1.1 m and its opening (under the 0.95 m portrait), the rugs',
the sign's and the stripe's sizes, the lockers within their slots and 1.35 m tall, the tables' tops at 0.55 m, the
bistro seats at 0.27 m, the parasols within 0.95 m with their canopy above the guests' heads, the hedges' boxes, the
string lights' span, the kiosk's and the chest's tops, and today's footprints for the rest; it knows two more mounts:
`over` (stands on a table top without a card) and `ceiling` for the string lights. `tools/blender/diner_render.py --kit
rooms --sets` renders the office, the staff room with the bay, and the terrace at their top levels as the game lays them
out (it imports the other kits for the pieces these rooms reuse).

### The surroundings' kit as built (`tools/blender/outside_build.sh` rebuilds, checks and renders it, about 25 minutes)

The neighbours are a backdrop, quieter than the diner: cream and cream_dk fronts (one in stone), a stone plinth, a
cornice a step darker than the wall (cream_dk on cream, stone on cream_dk), a cream parapet cap, warm stone roofs with
chrome_dk laps every 1.4 m and a few things on them (a stair hut, an air conditioner, a vent, a skylight, a chimney, a
water tank); a window every 3 m along a face, grey glass (chrome_dk) in rounded cream frames with a sill, some with a
blind half down (cream_lt, cream, cream_dk), some (on `block_2`, `block_3`, `block_6`) with a flower box on the sill
(within 0.15 m of the wall: those faces back onto the building). No cherry (the diner's) and no shutters. Where the camera
sees a ground floor: `block_7` is a deli (two shop windows in a mint_dk surround on wooden kick panels, a wooden door, a
wood_dk sign with DELI in raised cream strokes, a mint and cream striped awning), `block_5` a workshop (a roller door of
chrome ribs in a cream surround, a mustard sign, a mint_dk side door: it faces the car park), `block_4` a back door into
the alley under a mint_dk canopy with a lamp of lamp glass. The trees are leaf crowns of soft clumps (smooth lathed
ellipsoids, the faces one clump buries in another dropped) on a sturdy wooden trunk in a square pit (a cream_dk kerb, a
chrome grate with two rings of chrome_dk slots, wood_dk soil); their occlusion is baked darker on the crown's underside
and lower clumps (`Tree` in `outside.py`), so they read lit on top and shaded below without the shadow map (the low
tier). The street is chrome, ink, leaf and wood; the junk wood, cream_dk card and stone rubble. 34 models, 15.1k
triangles (and 1.07k in cards), 186 KB (the neighbours 7.4k of it).

| model | size x, y, z (m) | triangles + card |
|---|---|---|
| `block_1` (cream_dk, stone cornice; one row of windows above `block_6`) | 9.25, 11.49, 10.25 | 521 |
| `block_2` (cream, cream_dk cornice, flower boxes; behind the office and the kitchen) | 10.25, 8.62, 10.66 | 768 |
| `block_3` (cream, cream_dk cornice, a few flower boxes, a water tank; behind the kitchen) | 12.25, 12.84, 10.25 | 1211 |
| `block_4` (cream_dk, stone cornice; the alley's back door and lamp, extras `lamp`) | 11.25, 8.70, 11.28 | 1116 + 29 |
| `block_5` (stone, cream_dk cornice; the workshop beyond the alley, facing the car park) | 10.25, 10.99, 10.40 | 1356 + 49 |
| `block_6` (cream, cream_dk cornice, flower boxes; its side over the cashier's wall) | 9.86, 7.81, 10.25 | 509 |
| `block_7` (cream_dk, stone cornice; the deli on the street) | 9.85, 9.70, 13.07 | 1929 + 29 |
| `tree` (an egg of five clumps, widest at its foot) | 2.12, 4.14, 2.00 | 834 + 54 |
| `tree_round` (a broad dome of five clumps) | 2.31, 3.93, 2.34 | 783 + 54 |
| `tree_slim` (a slender pointed egg with three lobes) | 1.57, 4.35, 1.37 | 695 + 60 |
| `street_lamp` (ink foot, chrome post and swan neck, mint_dk hood over a lamp-glass bowl; extras `head`) | 0.59, 3.93, 1.38 | 382 + 45 |
| `curb` (a 10 m module: stone, a rounded cream_dk top 0.11 m over the asphalt) | 10.0, 0.11, 0.25 | 8 + 10 |
| `lane_dash`, `manhole` (flat on the asphalt) | 2.20 x 0.18, 0.73 x 0.73 | 22, 90 |
| `hydrant` (cherry, chrome caps) | 0.46, 0.81, 0.34 | 233 + 40 |
| `bench_street` (ink cast-iron ends, wooden slats, faces +Z) | 1.60, 0.91, 0.57 | 434 + 60 |
| `bin_street` (mint_dk barrel, mint bands, chrome lid) | 0.46, 0.88, 0.48 | 190 + 40 |
| `bike_rack` (two chrome hoops, a chunky mint bicycle with a basket) | 0.76, 0.89, 1.65 | 528 + 60 |
| `deli_planter` (cream_dk box, mint_dk rim, a clipped shrub in bloom) | 0.88, 0.91, 0.64 | 293 + 40 |
| `garden_wall` (a 5 m module: stone foot, cream_dk wall, cream_lt cap, a clipped leaf hedge to 1.05 m, a pier) | 5.0, 1.06, 0.58 | 240 + 10 |
| `car`, `car_2` (cream with a mint_dk stripe; mint_dk with a cream roof: glossy body, grey glass, chrome bumpers, ink wheels) | 1.78, 1.32, 4.01 | 640 + 60 |
| `parking_sign` (ink foot, chrome post, a mint_dk board with a raised cream P) | 0.60, 2.15, 0.24 | 180 + 40 |
| `low_wall`, `low_wall_end` (2 m modules: stone foot, cream_dk body, rounded cream_lt cap; + a pier) | 2.0, 0.63, 0.48 / 0.62 | 32, 162 + 20, 39 |
| `dumpster` (a mint_dk bin with a mint rim, an ink_lt lid ajar, ink castors, chrome bars) | 1.68, 1.17, 1.08 | 314 + 60 |
| `junk_plank`, `junk_plank_2` (wood with dark ends; weathered cream_dk, broken off; nail heads) | 1.0, 0.07, 0.22 | 78, 73 |
| `junk_crate` (an empty wooden crate, its lid askew) | 1.22, 0.54, 1.17 | 182 + 50 |
| `junk_box`, `junk_box_open` (cream_dk card, a tape strip and label; flaps open) | 0.78, 1.01, 0.77 / 1.26, 1.32, 1.08 | 68, 166 + 50 |
| `junk_heap` (a lobed mound of stone dust, plaster chunks, a broken brick) | 1.12, 0.20, 0.87 | 222 + 60 |
| `junk_weeds` (a clump and six blades of leaf) | 0.45, 0.21, 0.42 | 138 |
| `junk_tape` (mustard with ink stripes on both faces) | 1.0, 0.08, 0.02 | 64 |

`tools/blender/diner_check.py --kit outside` checks the neighbours against today's boxes (the foot within w x d, the
parapet's top at h + 0.3, nothing reaching over the building's back or left wall, windows lit by night present), the
curb's, the alley wall's and the garden wall's modules filling their run with their strips open only at its ends (and
their inner rows under the body), the trees' and the lamp's heights, the trees' crowns (not below 0.9 m, and 1.85 m up or
more 0.75 m out from the trunk), the lamp's `head`, the cars within a 2.6 x 5 m bay, the sign, and today's sizes for the
dumpster, the dash, the planks, the crate, the boxes, the heap, the weeds and the tape.
`tools/blender/diner_render.py --kit outside --sets` renders the pavement and the street in front of the terrace, the seven
neighbours round a stub of the building with the car park beyond the alley, and the courier bay at level 0 with its junk
as `ruins()` lays it out.

### Checks to repeat after every step

- Today's look is unchanged: the old look in the worktree against `git archive origin/main`, people and plates
  hidden and the clock stopped, differs in 0 pixels (full view, dining hall, kitchen, cashier, entrance, office, staff
  room, terrace, bay at levels 0 and 3, every room at its top level, night, low tier, phone; since the surroundings' kit
  also the street, the alley and the four back rooms in ruins with their junk). Run the shots one at a
  time: a single stray pixel can differ between two runs of the same checkout, so compare main against main first.
  Without the flag none of the toy look's files is requested (`performance` resource entries).
- Cost in the full view (the standard state: the bay at level 0), toy against today's look. Medium tier: 385 draw
  calls against 1075, 228.5k triangles against 145k, 12 shader programs. Low tier: 257 against 606, 125.7k against 72k.
  (The people in the shot vary from run to run by a few draws and up to 2k triangles: compare the groups.) The
  surroundings alone (the ground, the street, the neighbours, the street furniture, the alley, the car park): 18 draws
  and 24.2k triangles (medium; the near side's furniture and trees are in the shadow pass, the neighbours and the car park
  are not) against today's 97 and 1.6k; low 17 and 16.6k against 74 and 1.1k: the neighbours are 7.4k of it, the four
  street trees 3.1k (6.2k on medium, with the shadow pass), the car park 2.4k. Before the surroundings' polish (the
  clumped trees, the calmer neighbours, the car park, the far side): 15 draws and 18.6k (medium), 14 and 12.8k (low),
  the whole full view 382 and 222.9k (medium), 254 and 121.9k (low). The far side of the street is drawn only when the
  camera reaches across it: none of it in the full view or the phone's; panned to the street (14, 27, 16 m) the
  surroundings are 12 draws and 29.4k triangles against 9 and 12.5k before (the park's nine trees about 7k of it), the
  whole view 233 draws and 184k triangles, below the full view. The phone (390 x 844, medium): the surroundings 15 draws
  and 21.6k against 12 and 15.8k, the view 337 and 214k. At night three glow meshes more. The terrace,
  string lights out of the shadow pass and chunkier chairs: 21 draws and 23.5k (medium) against 20 and 23.9k before. The
  four back rooms in ruins with their junk (lv 0, not cleared out), medium: 498 draws and 197k triangles in all against
  today's 973 and 121k; those four rooms 178 draws and 19.5k against today's 163 and 8.9k (the junk is about three draws
  a piece: the body, its shadow, the card); low 317 and 108k against 551 and 61k. Before the surroundings' kit: 446
  draws, 206k triangles and 13 programs (medium), 312 and 110k (low). Before the back rooms' kit: 658 draws, 190k triangles and 14 programs (medium), 424 and 101k (low). The four back
  rooms alone, standard state (the per-room counts include the shadow pass on medium): the office 6 draws and 12.6k
  triangles against today's 55 and 6.1k, the staff room 29 and 11.8k against 70 and 5.8k, the terrace 20 and 23.9k
  against 141 and 20.8k, the bay at level 3 5 and 6.7k against 25 and 4.0k; low tier: 5 and 6.5k against 30 and 3.1k,
  20 and 6.3k against 46 and 3.0k, 14 and 12.5k against 74 and 10.5k, 4 and 3.5k against 15 and 2.0k. Everything bought
  (the office and the staff room at 5 with twelve lockers, the terrace at 4 with nine tables, the bay at 5), medium: 480
  draws and 229k triangles against 775 and 203k before the kit (old look: 1187 and 157k). The back rooms cost far fewer
  draws but about twice the triangles of today's few, crude pieces there. The kitchen alone (level 3, five stations), medium: 51 draws and 34k
  triangles against today's 97 and 46k; low: 32 and 18k against 52 and 23k. The entrance (level 5, five benches, five
  plants), medium: 34 draws and 15.7k triangles against today's 84 and 19.2k; low: 23 and 7.9k against 40 and 9.0k.
  The cashier (level 4, two registers, the birthday cake), medium: 18 and 5.7k against 47 and 7.1k; low: 13 and 3.2k
  against 25 and 3.5k (before the front kit the toy look was at 737 draws and 195k triangles, medium). The same holds
  at level 3 and with everything bought (level 5, three registers); at levels 1 and 2 the entrance (and the cashier at
  1) has fewer draws but more triangles than today's few, crude pieces there (level 1, medium: entrance 11 draws and
  4.9k triangles against 17 and 1.7k, cashier 8 and 3.6k against 28 and 1.8k). The triangles come from the walls
  (about 29k) and the kits; the dining hall's pieces are not instanced yet.

### Open points

- Seated diners hide most of a chair: the chibi figures are large next to the furniture. The chair tiers tell
  apart by colour and back height, but mostly on empty chairs. To settle when the characters get their turn.
- The pendant lamps still read as lollipops from this camera, and their shades are a loud yellow by day.
- Ink floor tiles read slightly navy, and contact shading barely shows on them. Chrome is pale on its key side.
- At night, mint outside the lamps' reach shifts to teal-blue.
- The target painting is warmer than the game at midday (it is a golden-hour picture). More warmth is a matter of
  `RIG.haze`, `RIG.key` and `TOY_GRADE`, at some cost to palette accuracy.
- Three of the four plant spots in the dining hall are hidden behind walls (in today's look too).
- Rebuilding a room leaks a few of today's resources (parasol textures, sphere geometries, the bay's sign): as on main,
  left alone. Under the flag none of them is made any more (the kitchen's dish pictures, the office's portrait, the
  terrace's parasols and string lights, the bay's sign are our own or made once, and the ruins' junk is the kit's).
- Kitchen: the back counters keep today's 1.26 m depth, so the cherry tops are large red areas (the target's counters
  are shallower); the stations' bodies hide behind the pass and only their tops tell them apart; the food on them,
  the dish pictures and their posts are still today's (the food kit's wooden boards read orange); the ice-cream bar
  has no glass (the kit material is opaque, a glass lid would hide the tubs); the wall cabinets' light strip and the
  doner's and pizza oven's glow barely show at night.
- The kitchen goes up to level 5 in the game (`MAXLV`); its furniture at 5 is level 4's.
- Entrance and cashier: the menu board hangs where today's does, on the wall facing the terrace, whose face the camera
  never sees (today's board was never visible either); the left wall over the benches would show it. The cashier's
  plant stands behind the dining hall's wall from this camera (as today's). The queue's posts have six sides (their
  feet read as hexagons close up). The cakes in the case are our own (the food kit's cost a thousand triangles each);
  the rest of the food waits for its turn. The routes into the cashier cross the counter's end and the cake case (as
  they cross today's counter and floating glass box: the floor plan is unchanged), and those into the line cross
  between the posts, so there is no rope. At levels 1 and 2 the rooms cost more triangles than today's (see the
  checks). Customers stand about in the entrance in the standard screenshot: the shot's setup empties the guests but
  not `G.queue` and `G.regs`, which then hold stale ids and block the line (in today's look too).

- The back rooms: they cost about twice today's triangles there (see the checks), though a tenth of the draws. The
  terrace's chairs have three tiers for today's four parasol steps (the top two share `chair_bistro_3`). The office's
  television, the staff room's television and plant, the bay's tyres stand behind walls from this camera, and the bay's
  kiosk and the office's plant mostly do (as today's); the owner's chair is mostly under the owner. The right string
  light post stands in the alley's planter (where today's pole stood). The uniform and helmet racks are small and busy
  from this camera. The courier bay looks empty until couriers are hired: its motors are today's vehicles (the
  characters' and vehicles' turn), and nothing of ours stands where they park.
- The surroundings: the neighbours are built only as this camera sees them (their fronts, +x sides and roofs; no -x or
  back faces, no windows where a nearer wall or roof hides them), so a camera that turned would see them bare. The
  things on their roofs make some taller than today's boxes (`block_3`'s water tank tops out at 12.8 m against today's
  10.8): behind or beside the building, never between the camera and the rooms. They stay out of the shadow pass, as
  today's boxes: the trees' and lamps' shadows don't reach them, their own windows cast none. Calmed to a backdrop (grey
  glass, stone roofs, no cherry, no shutters), they are plainer up close than the target's neighbours (mint glass,
  cherry roofs): the owner's call between a quiet backdrop and the target's colour.
- The trees: their crowns are smooth clumps of 12 to 18 sides, so their outline shows a few facets zoomed in. The square
  grates under the park's trees across the street are the street trees' (a park tree would stand in soil or a bed).
  The tree at x 36 stands where the couriers ride by on the pavement (0.8 m off its trunk): its crown is 2 m up there.
- The edges: the car park and the far side fill the plot right of the alley and the far side of the street. Beyond them
  (right of the car park, left of the deli, behind the park's two rows of trees) the ground is still the plain pavers and
  gravel, which the camera reaches only zoomed out or panned to its limits. The far side has no lamps: at night it stays
  in the sky's lilac. The cars are our own toy cars, not today's car kit; the truck and the van are still today's.
- The festoon (20 cm bulbs, a deeper sag, pennants) reads as a festoon in the full view now, though still a thin one;
  at night the bulbs are clearly lit. The glow discs round the lamps at night are the one thing outside the toy material
  (MeshBasic, additive, as today's lamp spheres), hidden by day.
- The mailbox by the front door is still today's red box with its flag (it carries the game's mail and its marker): with
  the characters or the interface. A ruin's junk costs about three draws a piece, as today's pieces did (a ruin is a
  passing state).

### Roll-out order

The characters and their vehicles (the couriers' motors, the food truck, the tour van), with the mailbox by the door; the
food and the kitchen's dish pictures; the interface art.
