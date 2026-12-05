# Ferdi's: the "toy diner" look

> **Since 2026-12-05 the toy look is the game's look.** `TOY` (js/idle4/toy.js) is on unless the address says `?look=old`, which still gives the look before it, untouched and without loading any toy file. Where this document says "under `?look=toy`" or "behind the flag", read "under `TOY`"; the check that used to compare the plain address with main now compares `?look=old` with it.


The art direction for Ferdi's (`idle4.html`), tried next to today's look behind `?look=toy`.
Status (2026-12-04): the light, the material, the walls, every floor, the furniture of every room inside the building
(the dining hall, the kitchen, the entrance, the cashier, the office, the staff room, the terrace and the courier bay),
the junk and the bare floor of a room in ruins, the surroundings (the neighbouring buildings, the street, the alley,
the far side of the street and the car park beyond the alley), the people (every guest, every member of staff, the
owner, the builder, the managers and the guests of note), the vehicles (the couriers' motors in their five tiers,
Victor's food truck, the tour van) with the mailbox, the tips, the scaffolding and the dust puffs, and the food (every
dish on the menu plated, carried, on the pass and left on a table, the food cooking on each station, the delivery bag,
the dish signs over the stations with pictures rendered from our own food) are built (see "As built" at the end). The
3D scene under the flag is all ours but for two code-built effects (the confetti, the lamps' glow). The interface
(2026-12-05, the first of three steps): its skin (panels, plates, buttons, bars, badges, bubbles, tags, frames) and its
core pictures (every portrait, the general icons, the room sheets' items, the dish pictures) are ours; the mini games'
art, the cook-offs' and the city's, and the story's illustrations are today's ("The interface as built").
Today's look is Kenney and KayKit kit models at three scales, flat canvas floors, a sun that sits behind the camera
and painted interface art on top: it reads as an asset-kit prototype. The toy look replaces it with one hand-made
miniature: a 1950s family diner built like a soft vinyl toy set, with our own models, surfaces, light and shader.

Without `?look=toy` the game must stay exactly as it is today (same pixels, same cost).

## The five rules

### 1. Palette (locked)

Six colours, each in three values, plus two neutrals. Nothing outside this table reaches the screen through the
world (the people add a small palette of their own: skin and hair tones and six clothing colours, see "The people as
built"; the food one of eleven food colours, see "The food as built"; Victor's truck its two rival colours).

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
- Characters are chibi figures 1.34 m tall (today's Kenney figures with their hair; world.js's comment says 1.6 m);
  ours are 1.36 m. Table tops are at 0.55 m, seat tops at 0.27 m, counters at 0.7 m.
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
  In the garage kit (`garage.glb`) it holds a face's PART as `(part + 0.5) / 16` in glTF's v (Blender's v is 1 minus
  that): 0 the body, 1.. what turns (a wheel, an axle's two wheels, the mailbox's flag). The node's extras `parts` give
  each part's pivot (`[x, y, z]`, glTF axes); every part turns about x. `garage.js` makes one skinned mesh of a model,
  a bone per part.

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
- The sixth set, the vehicles and the small things the game made of primitives (`assets/models/garage.glb`, built by
  `tools/blender/garage.py`, which imports the other kits' code the same way; `js/idle4/garage.js`), at today's sizes and
  places (world.js `vehicle`, `syncBikes`, the mailbox, `syncTips`, `puffAt`, `scaffold`). Every model is a `Rig`: its
  faces carry their part in `TEXCOORD_0.v` (above) and, where something turns, the extras `parts` its pivots. The motors
  `motor_rustbucket`, `motor_zippy`, `motor_vespetta`, `motor_volt`, `motor_viper` (the game's five tiers, `TIERS`): front
  +Z, origin on the ground midway between the axles (+-0.56 m), parts 1 the front wheel, 2 the rear (a wheel's pivot height
  is its radius), extras `seat` (where the courier's origin goes, `[0, 0.6, -0.22]`: people.js seats him there at scale 1,
  playing `drive`), `cushion` (0.555, the saddle's top under his bottom), `grip` (`[0.296, 0.767, 0.005]`: x, y, z of the
  right grip, mirrored; his mittens round it), `shield` (0.13: the back face of the leg shield, his soles 1 cm behind it).
  `food_truck` (Victor's) and `tour_van`: front +Z, parts 1 and 2 the front and the rear axle (both wheels of an axle one
  part), 5.6 and 4.6 m long as today's; this camera only ever sees their +x side and their back (they face -x in the
  street), so the truck's hatch and lettering and the van's windows are on +x. `mailbox`: its door +Z (to the street), part
  1 its flag on the +x side, modelled up; the game turns it to -90 degrees about x when there is no mail. `tip` (stands on
  the floor), `puff` (no card, origin at its middle), `scaffold_post` (2.56 m, SCAF.h + its cap), `scaffold_tube` (1 m
  along x, no card, stretched by the game). Victor's colours (the rival palette, below) are allowed on `food_truck` only, the
  people's skin and hair on the tour van's guests only.
- The seventh set, the food (`assets/models/meals.glb`, built by `tools/blender/food.py`, which imports the other kits'
  code the same way; kit key `meals`, the file named apart from today's `kit-food.glb`), at today's places and sizes
  (world.js `plated`, `syncPass`, `syncDirty`, `syncBags`, `carry`, the stations). `dish_<id>` for every dish on the menu
  (burger, hotdog, doner, pizza, noodle, fish, sushi, icecream) and `dish_dirty` (the plate left behind): stand on a top,
  origin at the middle of the foot, a card; within 0.31 x 0.31 m (the waiter's mittens are 0.316 m apart, plates sit
  0.24 m out from a table's middle and 0.35 m apart on the pass) and 0.23 m tall; elongated dishes (the hot dog, the
  sushi board) run along x; extras `carry` (glTF): where the dish's origin goes from the people's hold point (people.glb
  rig extras `hold`) when it is carried, `[0, -0.11, 0.075]`: its foot at the mittens' bottom, clear of the carrier's
  belly, coat, bow tie and neckerchief. `bag`: the delivery bag, on a top with a card, its `carry` `[0, -0.11, 0.06]`.
  `prep_<id>`: what stands on the dish's station (the food cooking): origin at the station's own (`station_<id>`), placed
  with it unturned, no card, its occlusion baked against the station (food.py `Prep`). `dish_sign`: the dish sign that
  stands at a station's `post` (origin at the post's foot, on the top), no card; extras `face` (the picture's middle over
  the origin, glTF), `face_r`, `face_yaw`, `face_tilt` (a +z-facing disc turned by Euler 'YXZ' (-tilt, yaw, 0) lies on
  the sign's face). The food's palette (`FOOD` in food.py) is allowed in this kit only.
- Under each model a contact-shadow card: a second primitive or child mesh with a material named `toy_shadow`,
  flat on the floor at y = 0.012, `COLOR_0.rgb` white and `COLOR_0.a` the shadow strength (0 at the rim, at most 0.5
  under the model), baked from the model's own occlusion of the floor. A card is a fan of about 50 triangles: its
  softness comes from the vertex strengths (the card shader eases them out), not from its triangle count.

### The people (`assets/models/people.glb`, built by `tools/blender/people.py`; `js/idle4/people.js`)

- A kit of parts on one rig, not a model per person: heads with their sculpted hair (`head_<style>`), bodies
  (`torso_<cut>`), sleeves with the mitten hands (`arms_short`, `arms_long`, `arms_shirt`), legs with the shoes
  (`legs_long`, `legs_shorts`, `legs_bare`), hats (`hat_<kind>`), glasses and facial hair (`face_<kind>`), and what is
  worn or held (`acc_<kind>`). One top-level node per part, named as the part, no transform, one mesh of one primitive in
  material `toy`, no card (the game puts a `toyBlob()` under every person). Metres at the game's scale, front +Z, modelled
  in the rig's rest pose (the arms straight out to the sides, as the clips expect) round the figure's origin on the floor
  between its feet.
- Vertex data as the kits' (`COLOR_0` rgb the part's default colour, a the baked occlusion; `TEXCOORD_0.x` the material
  id, `.y` 0.5), plus `TEXCOORD_1` = ((slot + 0.5) / 16, (bone + 0.5) / 16) in glTF's v: the colour slot a face takes
  from the person (0 `fixed` keeps the baked colour: eyes, mouth, soles, buttons, the clipboard, the hammer; 1 `skin`,
  2 `hair`, 3 `top`, 4 `top2`, 5 `bottom`, 6 `shoes`, 7 `accent`, 8 `hat`, 9 `hat2`, 10 `blush`) and the one joint the
  vertex follows (weight 1: rigid vinyl-toy parts, nothing stretches). Faces with different ids, slots or bones never
  share vertices. The occlusion is baked with the figure standing in its idle pose (the arms down) against a base figure,
  so the arms shade the body's sides and the head the shoulders whatever a person wears.
- The node `rig`: the skeleton as plain nodes, with the bone names and the hierarchy of Kenney's mini characters (root >
  leg-left, leg-right, torso > arm-left, arm-right, head), rest rotations identity, the joints at this figure's places
  (hips 0.33 m up, 0.095 m out; shoulders 0.555 m, 0.185 m out; the neck 0.60 m). Its extras: `palette` (the locked
  palette and the people's, sRGB hex), `slots`, `bones`, `hold` (where a carried thing sits in `holding-both`), `seat`,
  `hat_hair` (the hair style a head takes under a hat, people.py `HAT_HAIR`).
- The clips the game plays, Kenney's (CC0) at their own lengths (the views are timed for them), adjusted by the build:
  `idle`, `walk`, `sit`, `drive`, `holding-both`, `interact-right`, `attack-melee-right` (below).
- `people.js` (a dynamic import, with the kits): a person is a look, a key (`g:<n>` a guest, `<role>:<face>` a member of
  staff, `courier:<face>:<motor>`, `you`, `you:chef`, `builder`, `mgr:<room>`, `vip:<kind>`) for its parts and a palette
  name per slot. A look is merged once into one skinned geometry and cached (looks wearing the same parts share every
  buffer but their colours); each person gets its own bones (one Skeleton, the rest's inverse bind matrices shared), an
  AnimationMixer and one SkinnedMesh in `toyKit()`. Its face is makeChar()'s (`{ obj, mixer, actions, play, head }`) plus
  `toy`, `dress(look)`, `holdIn` and `holdAt` (where a carried thing goes), `dispose()`. The derived clips `walk-hold`
  (the walk's legs, the holding arms) and `sit-eat` (seated, the working arm) are made there, as assets.js and world.js
  make them for today's characters.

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
  with its food (`prep_<dish>`) and its dish sign at `post`, from our food kit (below, "the food"); if the food kit
  didn't load, today's food kit's props at the model's `top` and today's picture post at `post` (their pictures sharing
  one plane and one material per dish: today's code makes new ones at every rebuild of the kitchen, which is every
  upgrade bought in it). The courier bay's counter is the kit's `counter`, its shelf the kit's `shelf`, hung as in the
  kitchen (board at 1.32 m).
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
- The people (`people.js` and the kit `people`, loaded with the other kits; if either fails, today's characters are
  used): every guest, member of staff, manager, guest of note and the builder is ours, and so is the courier on the
  motor (makeBike is asked for no rider; ours sits on the motor's `seat` at x 1.1, as vehicle.js seats today's, playing
  `drive`). Looks instead of character ids: a guest by `c.ch % 32`, a member of staff by today's `(s.id * 5 + 2) % 12`
  (their face) and their role, a courier's helmet by the motor's slot, the managers and the guests of note by name.
  Their marks (hats, glasses, ties, bow ties, the clipboard, the hammer) are part of them, not meshes added on
  (`ROLE_LOOK`, `VIP_LOOK` and the managers' tie are today's only). The owner's chef's hat when he cooks swaps his look
  (`dress`). Everyone is pooled by look and reused when they come back (today only the guests were); a pooled person's
  hands are emptied. A carried plate or bag sits on the torso between the mittens, so it sways with them. While a
  person walks, the walk's pace follows the speed the sim moves them at (0.6 to 3.5 times its own: the clip covers
  1.5 m/s, the guests' pace), so the steps keep up with the floor. Culled off screen (a fixed bounding sphere: today's
  characters are never culled). Seated, in the desk chair, on the benches and the terrace's chairs as today (SIT, the
  kit seats' `kitSeat` hiding the blob).
- The vehicles and the small things (`garage.js` and the kit `garage`, loaded with the other kits; if either fails,
  today's are used and only then is today's car kit fetched): each a skinned mesh of one draw (a bone per turning part)
  and its baked card, at the game's scale. The couriers' motors (`garage.makeMotor(tier)`, made at once, not
  asynchronously as `makeBike`): one per courier in the bay at `MOTOR_AT`, riding `ridePath` as today, its wheels turning
  with its speed (`update(dt, speed)`, `makeBike`'s, without the lean and the springs, which do not show at this zoom);
  the courier sits on the `seat` at scale 1 (today's rider x 1.1 on a motor x 0.9). A motor of the old tier is dropped
  (its bones' texture freed) and one of the new made when the tier changes, as today. Victor's truck and the tour van:
  made once, hidden until their event, driven along the street as today (`vehiclesTick`), their wheels turning with the
  distance they cover; the truck's sign, lettering and burger are modelled (no sign planes, no food kit burger). The
  mailbox: ours at today's place, its flag eased up and down about x (today's about z). The tips: `tip` (three coins and a
  note in one piece) instead of four meshes. The dust puffs: one shared `puff` geometry in a see-through toy material of
  its own each (it fades), instead of a new sphere geometry a puff. The scaffolding round a room being worked on
  (`toyScaffold`): `scaffold_post` and stretched `scaffold_tube` at today's places, the outside kit's `junk_tape` three
  times as tall round its top, merged into one mesh per material (two draws), made when the work starts and freed when it
  ends. The confetti of a finished room: the palette's mustard, cherry_lt, leaf, mint_lt and milk in the toy material
  (one material a colour, not one a piece). The see-through ghost where the next station can go: the kitchen kit's
  plain `counter` (today's a box). The slab under each room's floor (never seen) is left out.
- The food (the kit `meals`, loaded with the other kits; if it fails, today's food is used; today's food kit is fetched
  only then, or when a kit whose rooms would fall back on today's pieces with food in them didn't load: the back rooms',
  the front's, the kitchen's, the garage's). Every dish, the dirty plate and the bag is an anchor, an empty Object3D put
  where today's `plated()` group went: on a table top (at `H.table`, its foot on the top: today's floated 5 mm), on the
  pass (0.77 m), on the bay's counter (0.63 m), in someone's hands (the hold point plus the kit's `carry`: a little lower
  and further out than today's plates, clear of the belly and the chin). Each frame (`mealsTick`, after everyone has
  moved) the anchors on show are written into one InstancedMesh per kind of food (its body in `toyKit()`; its card in
  `toyShadow()` for the anchors resting on something, none for those carried), made twice as large when a kind outgrows
  it: all the food in the building is two draws a kind on show (three on medium, the bodies cast shadows), whatever the
  number of plates. The bags on the counter stand 0.34 m apart, three a row in two rows, within its 1.25 m (today's
  overhung its end). A dirty plate is turned with its cup to the table's outer side (clear of the condiments), a little
  more or less by the seat. A station, its food (`prep_<dish>`) and its sign (`dish_sign` at the station's `post`) are
  merged once per dish into one mesh per material (two draws a station: the body, the card; today's food and post were
  two to six meshes more and the picture), and the sign's picture lies on a disc over its cream face:
  `assets/toylook/sign-<dish>.webp` (our own dish, rendered), fetched with the kit, in a glossy toy material of its own per
  dish (the enamel's sheen; lit like the rest, by the kitchen's lamps at night).
- Characters (and today's motors) carry a `toyBlob()` (ours r 0.3 m); our motors have their baked card. A character's blob is hidden while they sit on a kit chair
  or a kit bench (the dining hall's, the entrance's, the terrace's, the owner's desk chair). Today's room-glow planes and
  lamp pools are hidden: the lamps light the rooms themselves.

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

### The people as built (`tools/blender/people_build.sh` rebuilds and checks them, under a minute)

The figure is a soft vinyl toy built to the target painting's people: a large rounded head (a superellipsoid 0.68 m
wide, 0.71 m tall, 0.60 m deep: squarish in plan, fuller at the cheeks) with its hair sculpted on (a ledge at the
hairline, the hair 2 to 8 cm proud), a simple face (two glossy ink eyes, a little nose, a smile, cheeks in the skin's
blush, ears where the hair leaves them), a bean of a body (0.38 m across), short arms ending in mitten hands, short sturdy
legs in big round clogs with a sole band. 1.36 m to the top of the hair (today's figures 1.34 m), the head bottom at
0.60 m. Matte clay skin and hair (slicked hair glossy), cloth clothes (the velvety rim), glossy eyes, shoes, helmets
and hard hats, chrome on the clipboard's clip and the hammer's head. The heads, hats and glasses are modelled at 0.63 m
and grown about the neck (`HEAD_GROW`): the heads are what this camera sees of people, and at this size they read on a
phone.

Rig and clips: Kenney's bone names and hierarchy and Kenney's clips, so the game's code plays them as before; the
joints at this figure's places; every part rigid on its bone. The build takes Kenney's clips (character-male-a.glb, the
same in all twelve) at their lengths, translations doubled into metres, and adjusts the arms and the sitting:

| clip | length | this figure's |
|---|---|---|
| `idle` | 1.333 s | the arms hang 22° nearer the body (67° below the horizontal, Kenney's 45°) |
| `walk` | 0.667 s | the same; the legs swing ±50° as Kenney's, which covers 1.5 m/s with these 0.33 m legs |
| `sit` | 0.167 s | the legs straight out at 85° (Kenney's 75° dipped them into the seat's front), the hips 0.29 m down: on a chair at the game's y (0.27 + SIT.y) the bottom rests 1.5 cm over the seat, nothing dips into it |
| `drive` | 0.167 s | as `sit`; the hands forward to the handlebars (28° out, 22° down) |
| `holding-both` | 0.167 s | both arms forward (12° out, 16° down): the mittens either side of the hold point (0, 0.53, 0.23), under the chin |
| `interact-right` | 0.667 s | the hanging arm as `idle`; the working arm untouched where it reaches forward (the droop weighted by how far it hangs) |
| `attack-melee-right` | 0.417 s | as `interact-right` (the builder's hammering) |

The cast (people.js): 32 guest looks (`c.ch` picks one: today's 12), each a hair style, a cut and colours: 15 hair
styles (bald, crop, short, side part with a quiff, slicked, bob, curly, wavy with long hair, a balding horseshoe, pulled
back, long, bun, ponytail, two buns, a braid), all five skin tones, six hair colours (black 5 of the 32, brown 9, chestnut
5, ginger 4, blond 3, grey 6: from above the hair is most of what shows), ten cuts (tee, jacket over a shirt, waistcoat,
uniform coat, dress, skirt, dungarees, a striped top, hoodie, chef's whites), short or long sleeves, trousers, shorts or
bare legs, glasses, a beard or a moustache on some. The staff: each role a uniform over one of twelve faces (today's
`(s.id * 5 + 2) % 12`): the cook in whites with cherry buttons and a cherry neckerchief under a toque; the waiter in a
cherry waistcoat over a milk shirt, an ink bow tie and a milk half apron; the cashier in a mint cap with a milk brim and a
mint tee; the courier in a cherry hoodie with a mustard satchel and a glossy helmet in the motor's colour (cherry,
denim, mustard, mint_dk, plum: today's helmets in the palette), worn on foot too. Under a hat a style that would poke
through becomes a flatter one (`hat_hair`: a bun, two buns or a braid pulled back, curls and a quiff short, wavy long, a
ponytail pulled back under a helmet). The owner (`you`) is the face on the office button (you.webp): brown curls, a milk
tee, denim dungarees with wooden straps; when he cooks, the toque with the cherry band (today's mark) over short hair. The
builder: a mustard hard hat, a tangerine hi-vis waistcoat over denim, a beard and a hammer. The managers as their
portraits (assets/ui4/faces): Rosa a cherry dress and black waves, Marco slicked hair, a moustache, an ink waistcoat and
bow tie, Aiko a black bob under a toque in whites, Mr. Patel balding and grey with glasses and a moustache in a brown
cardigan, Lou a chestnut ponytail and a navy and milk striped top, Greta a blond braid, a leaf polo and a clipboard, Dex a
backwards cap, a headset and a tangerine hoodie. The guests of note keep today's marks: the critic a bowler with a
cherry band, a monocle, a moustache, an ink suit and tie; the star sunglasses, long blond hair and a plum dress; the
inspector a navy peaked cap with a brass badge, a navy coat, a moustache and a clipboard. Tour van passengers are guests.

The people's palette (people.py `PPL`, written to the rig's extras; the locked palette's colours are used for clothes too):

| | | | | | |
|---|---|---|---|---|---|
| skin | `skin_1` `#f8dac2` | `skin_2` `#efbf98` | `skin_3` `#d79f70` | `skin_4` `#a9704a` | `skin_5` `#6f4932` |
| blush (per skin) | `#f2a7a0` | `#ec9a86` | `#d9826a` | `#a85c48` | `#7c4536` |
| hair | `hair_ink` `#332e37` | `hair_brown` `#5b3b29` | `hair_chestnut` `#8c522f` | `hair_ginger` `#cf6b34` | `hair_blond` `#e6bd6c`, `hair_grey` `#bcb6b0` |
| clothes | `denim` `#5677a6` | `navy` `#3e4b6f` | `plum` `#8b68a8` | `sky` `#8dbad9` | `tangerine` `#ea8a3d`, `rose` `#e696a5` |

The kit: 51 parts, 166.8 KB (Draco), the rig, seven clips.

| parts | triangles |
|---|---|
| heads (15 styles; with their buns, ponytail, braid or long back) | 294 (bald) to 454 |
| torsos (tee, jacket, vest, coat, dress, skirt, overalls, stripes, hoodie, chef) | 168 to 240 |
| arms (short sleeves, long, shirt sleeves), with the mittens | 154, 210 |
| legs (trousers, shorts, bare), with the shoes | 128 |
| hats (cap, cap worn backwards, peaked cap, toque, hard hat, helmet, bowler) | 100 to 134 |
| glasses, sunglasses, monocle, moustache, beard | 12 to 48 |
| bow tie, neckerchief, tie, apron, satchel, clipboard, hammer, headset | 16 to 96 |

A person costs one draw call (two on medium with the shadow pass) and their blob, against today's two skinned meshes,
the blob and their hat's two or three meshes (3.8 meshes a head). Triangles per look: the guests 792 to 1032 (894 on
average), waiters 879, cooks 981, cashiers 997, couriers 1075 (helmet and satchel; at most 1122), the managers and the
guests of note 852 to 1052; today's figure is 723, a cook with today's toque about 1100. One more shader program (the kit
material skinned). `tools/blender/people_check.py` checks the parts against the contract (nodes, one primitive,
attributes, Draco, budgets, material ids, one slot and one bone per face, each part on the bones it may use, fixed
colours in the palettes, the occlusion's range), the rig (names, hierarchy, joints, no rest rotations, extras), the clips
(their names and Kenney's lengths, the targets, unit quaternions, the sitting's drop and legs), and the figure posed: a
guest stands on the floor, 1.36 m tall, within 0.37 m of its middle with its arms down and its triangle budget; sitting
(`sit` at the chair's and the desk chair's y) the bottom rests on the seat and nothing dips into it; in `holding-both`
the mittens are either side of the hold point; every hat clears the hair it is worn over (its crown above the hair's top,
no hair vertex outside its shell between its corners: a ray from the head's middle) and no peak hides the eyes from
the camera.

### The garage kit as built (`tools/blender/garage_build.sh` rebuilds, checks and renders it, about 2 minutes)

Toy scooters, a villain's food truck, a friendly minibus and a few small things, in the kits' language: soft slabs swept
from a silhouette with every edge rounded, chunky round wheels, lamp glass for every lamp (the headlamps, the tail lamps,
the truck's lettering and the light in its hatch, the volt's strips glow at night through the material's own glow; no
lights are added), stickers (flat polygons) for stripes, bands and stars. Each motor is built round the courier as people.py
poses him in `drive`, whose legs stick straight out at the seat's height and whose hands reach only 0.23 m forward: so the
leg shield stands right in front of his soles (the step-through toy scooter's shield doubles as his footrest), the bars
sweep back from the headset over the shield to grips inside his mittens, the box stands on a rack behind him low enough to
clear his helmet. The five tiers are told apart first by their colour and their box (what shows round the rider from this
camera), then by gloss, chrome and lamps: a dull mismatched moped with a taped cardboard box, a mint plastic scooter, the
classic cherry one with chrome and whitewalls, a white electric one with glowing mint strips and a silver lid, a glossy ink
sports scooter with cherry fairings, twin lamps, a smoked windscreen, chrome exhausts and a big box with a mustard star.
12 models, 15.8k triangles (and 0.6k in cards), 140 KB.

Victor's colours (garage.py `RIVAL`, on his truck only; the kit check refuses them anywhere else): a deep plum and a sour
lime, the villain's pair, apart from Ferdi's cherry, cream and mint and still a soft toy's colours.

| Colour | light | base | dark | Used for |
|---|---|---|---|---|
| rival_plum | `#8a5aa3` | `#663a80` | `#43264f` | the body, the skirt and the doors, the sign board, awning stripes |
| rival_lime | `#dbe36c` | `#b9c63a` | `#7f8c22` | bands, hubs, the hatch's frame, the lettering (lamp glass), awning stripes |

| model | size x, y, z (m) | triangles + card |
|---|---|---|
| `motor_rustbucket` (cream_dk body with rust patches, a mint_dk shield off another bike, a dented stone fender, a taped saddle, one dull lamp, a cardboard box with tape and a label) | 0.73, 0.99, 1.83 | 1790 + 60 |
| `motor_zippy` (mint, a milk stripe and shield, a fly screen over a round lamp, a mint_lt box with a mint_dk lid) | 0.73, 1.02, 1.84 | 1430 + 60 |
| `motor_vespetta` (cherry, full side panels, a cream shield inside with a chrome edge and horn grille, two round mirrors, whitewalls, a leather saddle with cream piping, a cherry box with a cream band and lid) | 0.73, 1.12, 1.87 | 1586 + 60 |
| `motor_volt` (milk with chrome_lt panels, mint lamp-glass strips round the shield and along the body and the box, twin lamps, a clear windscreen, mint disc wheels, a milk box with a silver lid and a mustard bolt) | 0.73, 1.10, 1.88 | 1608 + 60 |
| `motor_viper` (ink with cherry fairings and a mustard pinstripe, wide wheels on chrome hubs, twin lamps under a smoked windscreen, mirrors, chrome twin exhausts and a grab rail, a backrest, an ink box with a cherry lid, a mustard star and chrome rails) | 0.73, 1.19, 1.93 | 1962 + 60 |
| `food_truck` (a rounded plum cab with a scowl of chrome grille and lidded lamps, a tall kitchen box with lime bands; on +x the hatch, lit inside, a chrome counter with ketchup and mustard, a striped awning, a menu; on the roof GRISTLE BURGER in lime lamp-glass letters and the burger mascot, scowling; GB and the tail lamps on its back doors) | 2.66, 3.29, 5.91 | 4134 + 76 |
| `tour_van` (mint under cream_lt, a cream V on its nose, round lamps, chrome bumpers; four windows along +x with a guest in each, a back window; a roof rack with five suitcases strapped on, a TOURS board) | 1.91, 2.68, 4.88 | 2218 + 80 |
| `mailbox` (a cherry box with a round top on a wooden post and a stone foot, a cherry_dk door with a chrome latch, a milk envelope on its side, the mustard flag) | 0.41, 1.22, 0.58 | 578 + 50 |
| `tip` (three mustard coins askew, a folded leaf note with a milk band) | 0.43, 0.11, 0.28 | 218 + 40 |
| `puff` (four soft lumps of cream_lt) | 0.76, 0.57, 0.54 | 80 |
| `scaffold_post` (a mustard tube on a chrome foot, chrome couplers at 1.1 m and the top) | 0.22, 2.56, 0.22 | 172 + 40 |
| `scaffold_tube` (mustard, 1 m along x) | 1.00, 0.09, 0.09 | 28 |

`tools/blender/diner_check.py --kit garage` checks the contract (as for the other kits, Victor's colours allowed on his
truck and the people's skin and hair on the van's guests, the tube's occlusion allowed to be all open: nothing is near a
tube in the air), the parts (one a face, a pivot each, every wheel round its axle with its radius the axle's height, on the
ground), the motors' width (the bay's slots are 1.45 m apart), length and extras, today's lengths for the truck and the van,
the mailbox's height and its flag's pivot, the tip's, the puff's and the scaffolding's sizes; and it seats the courier
(people.glb's head, hoodie, long sleeves, trousers, helmet and satchel, posed in `drive` as people_check poses them) on
every motor: his bottom on the cushion (0.000 m on all five), his mittens round the grips (their middles 0.042 m from the
grip line), his toes 0.010 m behind the shield, nothing of him more than 0.013 m inside the motor (a mitten round a grip's
end; a point counts as inside when the nearest face looks away from it and an odd number of faces lie over it, so a thin
open windscreen in front of the helmet does not). `tools/blender/diner_render.py --kit garage` renders the cells with the
vehicles turned as the game turns them (the motors' fronts to +x as parked in the bay, the truck and the van to -x).

### The food as built (`tools/blender/food_build.sh` rebuilds, checks and renders it and renders the dish pictures, about 5 minutes)

Chunky toy food in big simple shapes and strong colours. Each kind of dish has a vessel of its own, so the kinds read
apart where a plate is a few pixels wide: the burger, the dürüm (the doner) and the dirty plate on a round milk plate
(a foot, a thick rolled rim), the hot dog on an oval one, the pizza on a chrome tray, the noodles in a mint bowl, fish &
chips in a cherry diner basket lined with checked paper, the sushi on a pale wooden geta, the ice cream in a chrome coupe
on a milk saucer. The food stands proud of its plate (a tall burger with the cheese's corners hanging out, the dürüm's
heaped open end, the bowl's nori sheet and chopsticks, the sundae's cream, cherry and wafer, the fillets' tails): from
this camera the height and the silhouette tell a burger from a pizza more than the colours do. 19 models, 6.0k triangles
(and 0.4k in cards), 92 KB.

The food's colours (food.py `FOOD`; the kit check allows them in this kit only), one value each (the shader does the
light and the shade), in the toy look's soft, saturated tone:

| | | | |
|---|---|---|---|
| `bun` `#e0974c` a toasted bun, the crust, the cone | `bun_lt` `#f3c98b` crumb, tortilla, raw dough, the wafer | `patty` `#6b3b29` a grilled patty | `lettuce` `#86c447` lettuce, scallions, wasabi |
| `sausage` `#c55a3b` the hot dog's | `fries` `#f6cd5c` fries, the lemon | `batter` `#e9a94a` the fish's batter | `noodle` `#f2d98f` noodles |
| `salmon` `#f58a63` salmon | `berry` `#f39cb4` a strawberry scoop, pickled ginger | `kraft` `#c9985f` the bag, the dürüm's sleeve | |

It takes the locked palette's too: cherry and cherry_lt (ketchup, sauce, tomato, the bag's band, the basket), cherry_dk
(pepperoni, the dirty plate's smear), mustard (cheese, mustard, the yolk), leaf (basil), milk and cream (plates, rice, egg
white, vanilla, whipped cream, the takeaway box), wood (doner meat, the geta's feet), wood_lt (the broth), wood_dk
(chocolate, the wok's handle), ink (nori), mint (the bowl, a mint scoop), chrome (the tray, the coupe, the wok, the sign's
post).

| model | what | size x, y, z (m) | triangles + card |
|---|---|---|---|
| `dish_burger` | a glazed bun, lettuce, tomato, a cheese slice with its corners hanging, a thick patty | 0.29, 0.16, 0.29 | 354 + 40 |
| `dish_hotdog` | a split bun, a glossy sausage poking out at both ends, a mustard zigzag; an oval plate | 0.29, 0.09, 0.20 | 384 + 40 |
| `dish_doner` | a dürüm lying across the plate, its open end (meat, lettuce, tomato) to the camera, the back half in a kraft sleeve with a cherry band; a heap of salad, two tomato wedges, a dollop of yoghurt | 0.29, 0.12, 0.29 | 345 + 40 |
| `dish_pizza` | a golden crust, red sauce showing at its edge, cheese, six pepperoni, basil; a chrome tray | 0.29, 0.04, 0.29 | 344 + 40 |
| `dish_noodle` | a mint bowl, broth, a heap of noodles with two strands over it, half an egg, a nori sheet, scallions, cherry chopsticks across the rim | 0.30, 0.15, 0.25 | 391 + 40 |
| `dish_fish` | a cherry basket, checked paper up at the back corners, a heap of chunky fries, two battered fillets with tails, a lemon wedge | 0.29, 0.09, 0.21 | 360 + 40 |
| `dish_sushi` | a pale geta (long along x) on two feet: three maki (salmon, cucumber), two salmon nigiri, wasabi, ginger | 0.29, 0.08, 0.16 | 395 + 40 |
| `dish_icecream` | a chrome coupe on a milk saucer: strawberry, vanilla and chocolate scoops, cream, a cherry, a wafer | 0.19, 0.22, 0.20 | 406 + 40 |
| `dish_dirty` | the plate left behind: a smear of ketchup, a crust, crumbs, a crumpled napkin; a soda cup with a mint straw | 0.29, 0.14, 0.29 | 323 + 40 |
| `bag` | kraft paper, its top folded over, Ferdi's cherry band round it, a cream badge with a cherry F | 0.23, 0.17, 0.15 | 268 + 40 |
| `prep_burger` | three patties on the griddle (one with its cheese melting), a bun's two halves toasting | on the griddle | 236 |
| `prep_hotdog` | four sausages in the grooves between the rollers | on the rollers | 224 |
| `prep_doner` | a dürüm being wrapped on a sheet of kraft paper, right of the cone | on the top | 100 |
| `prep_pizza` | a raw pizza on the peel: pale dough, red sauce, white cheese, pepperoni | on the peel | 198 |
| `prep_noodle` | the wok in its ring, tossing noodles, peppers and greens; a milk takeaway box with a cherry band and a wire handle | on the burner | 358 |
| `prep_fish` | fries piled in the left basket, a fillet in the right; fish and fries draining on the tray | on the fryer | 341 |
| `prep_sushi` | a board with a long roll, three cut maki, a block of salmon, two nigiri; a knife | on the lacquer | 394 |
| `prep_icecream` | three cones in a chrome stand (strawberry, mint, chocolate), two stacks of cups, a scoop | on the shelf | 349 |
| `dish_sign` | a cherry enamel disc (0.48 m) with a cream face on a chrome post with a foot, a mustard knob; turned 45 degrees to the camera and leaning back 14 degrees, its middle 1.15 m over the station's top | 0.36, 1.44, 0.36 | 268 |

Today's food, for comparison (Kenney's food kit, one draw a piece): a plated dish was the plate (140 triangles) and the
dish (burger 294, hot dog 272, sandwich 176, pizza 1208, bowl 210, fish 233, three maki 168, sundae 316): 316 to 1348,
two to four draws; the dirty plate 828 triangles in five draws (three sphere crumbs of 192 each); the bag 46; the food
on the stations 148 (ice cream) to 1208 (pizza), 3.6k for all eight, and a post and a picture plane each. Ours: a dish
323 to 406 (+ a 40-triangle card when it rests on something), the food on all eight stations 2.2k and the eight signs
2.1k.

The dish pictures. `food.py --fine 3` builds the dishes and the bag again with three times the sides on every round part
(the same code: the game's kit is FINE 1), `diner_render.py --kit meals --pictures` renders them with one camera for all
(orthographic, 45 degrees round from the front right, 36 degrees down, framed on the plate's size so they keep their
sizes) and the kit sheets' light and runtime-like material, on a transparent film, and `food_post.py` makes of each
render, with an outline that follows the edge's colour darkened towards the lilac ink (icons_post.py's way, its helpers
imported): `assets/toylook/sign-<dish>.webp` (256 px: the dish cropped to its silhouette on the sign's cream enamel,
within the disc's inscribed circle; 6 to 8 KB each), the icons `icon-<dish>.webp` and `icon-bag.webp` (512 px, transparent,
the dish with its soft shadow, the same margin and outline for all; 25 to 36 KB each, not wired into the interface yet)
and `food.json` (the manifest: the files, their sizes, the camera, and for each icon the interface pictures it could
replace: `assets/story/dish-<dish>.webp`, which ui.js's `DICON` shows in the order and cooking bubbles, the kitchen's
station items, the new-dish note and the cook-offs' dish chips and flying plates; `assets/ui4/cook/burger.webp`, the cook
game's finished burger; `assets/ui4/items/bag.webp`, the bay's bags item). The renders are the same pixels on every run
(EEVEE on this machine; only the PNGs' metadata differ), so the pictures rebuild byte for byte.

`tools/blender/diner_check.py --kit meals` checks the contract (the food's colours allowed), every dish within 0.31 x
0.31 m and 0.23 m tall with its `carry`, the bag within 0.26 x 0.18 x 0.2 m (the motors' boxes are 0.4 m and more inside);
each station's food against its station (kitchen.glb): within its footprint, nothing sunk into it more than 6 mm (0 to 2
mm: the patties on the griddle), every part within 1.2 cm of the station or of the food it lies on or against, clear of
the sign's post; the sign's disc clear of every station and its food; carried, every dish and the bag at the people's
hold point plus its `carry` against a waiter, a cook, a courier and the owner (people.glb's parts posed in
`holding-both`, every head): nothing of it inside the carrier (a point counts as inside when the nearest face looks away
from it and at least five of the six axis directions cross the people's shells an odd number of times: the parts are
open at the neck and the sleeves; pushed 12 cm back into the belly, every dish fails), its rim within the mittens (1 to
7 cm inside them); on a table 0.24 m out, in front of a seated guest, nothing of it inside the guest (11 to 16 cm clear).
`tools/blender/diner_render.py --kit meals` renders the cells (the dishes on the dining table, the bag on the kitchen's
counter, each station's food on its station, the sign on the grill).

### The interface as built (`tools/toyui/build.sh` rebuilds it, about 15 minutes)

The first of three interface steps (2026-12-05): the interface's skin and its core pictures. The HTML over the scene is
in the toy language: cream enamel panels and bars in a cherry band and a thin chrome trim, cherry title plates with two
chrome rivets, thick pressable toy buttons, cream plaques with a cherry number disc over the rooms, portraits and icons
that are our own toy people and toy objects. Layout, texts and behaviour are today's. Under the flag only.

How the game does it:
- `js/idle4/toyui.js` (a dynamic import, `main.js` awaits it under the flag before the interface is made): the skin's
  two style sheets (`css/idle4-toy-skin.css`, generated; `css/idle4-toy.css`, written), the class `toyui` on the root
  element (every rule of the skin hangs from `:root.toyui`), the manifest `assets/toyui/ui.json`, and the pictures of
  its `preload` decoded before the boot screen goes (every skin part and the first screen's pictures: nothing pops in,
  nothing shifts; at most 4 s, then it goes on).
- `toy.js` exports `PICS` and `pic(path)`: our picture for today's path where the manifest has one, today's otherwise,
  and always today's without the flag (`PICS` stays empty). Every picture path of the interface goes through it:
  ui.js's `ICON`, `ART`, `UI`, `FACE` (and so `DICON`, `IT`, the faces, the mail pictures, Uncle Ferdi), world.js's
  dish bubbles, the arrow and the hammer over the rooms, mini.js's `IMG` (the mini games and fix.js), arena.js's map
  and arena. The item icons and Uncle Ferdi's picture are made when shown (they were strings made when ui.js loaded,
  before the manifest is read). The events' marks (today emoji) are our pictures under the flag: Victor's truck and
  the tour van (the garage kit's), the star, the gems, the clipboard. Two marks the markup draws as text or line art
  are drawn by the skin's CSS: the settings gear (our `gear` icon) and the mailbox's envelope over the scene.
- A later step adds its pictures to a group of the manifest (or a new group in `manifest.py`'s `GROUPS`) and runs
  `manifest.py`: no code changes.

The skin (`tools/toyui/skin.py`, plain python3 + numpy): every part is a few raised layers (rounded rectangles and discs:
a body, a band, a chrome trim, a lip) on a height field, lit as the scene is lit: one key from the upper left (bevels
facing it go to the colour's light value, the others to its dark value shifted lilac; the palette's three values are the
ramp, so a lit cream is cream_lt, not white), gloss on enamel, chrome as a painted sky-and-floor reflection, lilac
occlusion in the creases, an ink outline (the edge's colour darkened towards the lilac ink) round what sits over the
scene, a soft lilac-ink drop shadow; rendered at 12 pixels a CSS pixel and brought down to 3 (crisp on a 3x phone), webp
(colour at quality 92, the alpha exact). Each part is a nine-slice: `css/idle4-toy-skin.css` holds its whole
`border-image` (the picture, its slices, their widths in CSS pixels, its outset for the shadow and outline) as
`--tk-<part>`, at full, three-quarter (`-s`) and half (`-xs`) size; a round part (the discs, the bubbles, the close button,
the round frames) is drawn whole as the middle of a nine-slice with no edges (four quarters meeting in the middle left
hairline seams) at each size the CSS draws it (`--tk-disc-cherry-30`). A border-image draws without changing a box, so
the layout is today's: a button's lip and a row's edge hang under the box, as today's buttons' 3 px lip did.
The parts (67 pictures, 244 KB): `panel` (the windows and the room sheet; the sheet without its bottom edge on a phone),
`title` (the title plate), `plate` (the top bar, the room plaques, the quest bar), `banner-*` (the event banner, flush
left: cream, cherry for Victor, mustard for the critic and the star, mint for the inspector and the van, wood, chrome for a
slump), `btn-*` and `btn-*-on` (cherry the main action, mustard claim and buy, mint on and positive, cream the secondary,
grey disabled; pressed: the lip 2 px thinner while the CSS moves the button 2 px down, so the face sinks and the lip's
bottom stays), `close`, `row`, `row-mint`, `row-mustard`, `row-cherry`, `row-chrome` (list rows, cards, tiles), `well`
(an icon's recess in a row), `inset` (notes, the chart, progress boxes, the reward), `track`, `track-ink` and `fill-*`
(bars), `pill-*` (counts, badges, tags, prices, gifts), `toast-*`, `disc-cherry`, `disc-mustard` (a ruin), `disc-mint`,
`dot`, `bubble`, `bubble-mint`, `bubble-cherry` (over people), `ava-sq-*` and `ava-round-*` (portrait frames: a chrome ring
round a field, mint ours, cherry Gristle's, mustard Rita's and the guests of note's, cream the regulars'), `frame` (round a
story picture, a room's snapshot, a mini game's stage), `tab-cherry`, `tab-cream`, `navbar`, `rule`, `screen` (the ad's
stand-in).
Text takes the palette's colours: ink (`#2b2a33`) on cream, ink_lt for the second line; cream with an edge in the colour's
dark on cherry and mint; ink on mustard; numbers in the top bar in ink, the team in cherry, income in mint_dk, fame in
wood_dk; nothing outside the palette (and the cards' lilac ink). The game's display face (Rubik ExtraBold, Fredoka) is kept. Over the scene every plate,
pill, tag and bubble has the ink outline, the chrome rim and the lilac drop shadow: they stay readable over the cream
floors, the checkered hall, the deck, the dark street and at night (the paintover's weakness, cream on cream, solved by
the edge rather than a darker plate). The backdrop behind a window is the lilac ink at half strength. In the top bar the four
cells share the plate by what they hold (today in four equal parts) and its icons are 26 px (today 32, pulled 4 px into
the cell before them): a team count of 12/12 no longer runs under the cash icon on a phone (today it does), and cash in
the hundred billions with gems in the tens of thousands still fit, edge to edge.

The pictures (one recipe per kind; the look in `tools/blender/toyui_look.py`, the post step in `tools/toyui/pics.py`):
- One material: the kits' runtime contract read as the kit sheets read it (colour and occlusion from `COLOR_0`, the
  surface from `TEXCOORD_0.u`); modelled pieces get the same surfaces by palette name, and the icon script bakes their
  occlusion into `COLOR_0.a` as the kits do. One light: the toy rig placed in each camera's frame (the key from the
  screen's upper left, a weak cool fill from the right, a faint warm rim, cream sky and lilac ground), at each kind's
  strengths (KINDS: key, fill, rim, front, the ambient's strength and ground). Gloss at roughness 0.23: a toy's clear
  highlight. Cameras, orthographic: `icon` (items too) 30 degrees round from the front right and 24 down, `dish` 30 round
  and 40 down, both with a firm key (4.4), a brighter rim (1.8) and a weaker ambient (0.72): a deeper shaded side, so a
  reward reads as a glossy object; `face` 22 round and 3 down on one fixed box (the head, the neck, the shoulders and the
  upper chest; every head the same size, a tall hat cut by the frame), with a soft warm light from the front, a warm
  ground and the baked occlusion's lilac at 30% (the first pass, frontal with a lilac ground, turned light skin
  purple). Post: icons, items and dishes cropped to their silhouette with one margin (192 px, 8 px margin, a 6 px
  outline (icons 5 px: they sit in 26 to 32 px boxes), saturation 1.25 for icons, 1.2 for items; dishes a 4 px margin and 1.4: the food fills its well and reads
  rich); faces keep their framing (256 px, 6 px outline, saturation 1.15; Rita 384 px for her talk box). No shadow is
  baked into a picture: the CSS gives each one a small lilac-ink drop shadow. Webp at quality 88.
- The interface's accents (`toyui_look.py` `UIX`): three colours in three values that the locked palette lacks and a
  game's rewards need, allowed in the interface's pictures only (never in the 3D scene, never in the skin): gold
  (`ui_gold_lt` `#ffd95a`, `ui_gold` `#f2a922`, `ui_gold_dk` `#b86f12`: coins, trophies, stars, the sun, Rita's pencil,
  earrings: mustard reads as a yellow, not as metal), a banknote and "good" green (`ui_green_lt` `#9be86a`, `ui_green`
  `#5cc23f`, `ui_green_dk` `#358a2a`: cash, the thumbs up, the upgrade arrow, the happy end of the mood scale: leaf is
  the plants' dull green) and a jewel violet (`ui_gem_lt` `#b78cff`, `ui_gem` `#7b4fe0`, `ui_gem_dk` `#4e2fa6`: the
  gems, the premium currency, which in plum read as fruit).
- Portraits (`tools/blender/toyui_faces.py`, 32 pictures, 271 KB): every face of `assets/ui4/faces` and Uncle Ferdi's
  photo (`assets/story/ferdi.webp`), as busts of our toy people put together from people.glb as people.js puts them
  together (the same parts and colours as the figure in the scene, a hat swapping the hair style by `hat_hair`), posed
  in idle, smoothed and subdivided twice (the kit's 16-sided heads read as facets at this size; the shapes stay). Each
  has a face of its own (`tools/blender/toyui_face.py`; the kit's one face, two dot eyes and a little smile, is taken off
  the head copy): raised stickers following the head's surface, a little larger than the kit's face so they read at
  32 px: glossy ink eyes with a white glint, lids in the skin's colour (half shut, sleepy, angry, sad), or shut and happy,
  or winking; tapered brows darker than the hair (arched, raised, one raised, angry, worried, flat, thick); a mouth (a
  closed smile, a smirk, a frown, a flat line, an "o", a grin with its top teeth, a laugh with teeth and a tongue, a
  clenched grimace), cherry with lipstick; a moustache as a chunky ridge in its owner's style (twirl, handlebar, pencil,
  walrus; the kit's moustache part left off); blush, freckles, lashes, gold hoop earrings, a beauty spot, a sticking
  plaster, bubble gum, a pencil, a head wrap; the kit's glasses in red frames, its sunglasses pushed up. Each character's
  face (`FACES` in toyui_faces.py) is taken from today's painted portrait of the same person: the owner's wide-eyed grin,
  Rita's shut-eyed laugh and the pencil over her ear, Rosa's red-lipped grin and hoops, Marco's half-shut eyes and
  twirl, Aiko's lashes, Mr. Patel's laugh behind his glasses under a walrus, Lou's wink and her sunglasses up, Greta's
  smirk and raised brow, Dex's grin and freckles, the critic's raised brow over his monocle and his pursed mouth, the
  inspector's stern walrus, Victor's half-shut smirk under a twirl, Dolores' red smirk and beauty spot, Chef Baron's
  scowl and handlebar, Mrs. Sharp's glare, frown and red glasses, Todd's cocky grin, Pip's bored eyes and bubble gum,
  Brick's clenched grimace and plaster, Kyle's freckled smirk, Sly's sleepy smirk and pencil moustache, Uncle Ferdi's wink
  and laugh, Bruno's laugh in his beard, Mrs. Okafor's content smile under a tangerine and gold head wrap, the reporter's
  bright grin; the regulars a laugh, a scowl, a grin, a content smile, a laugh, a frown, a wink, a grin (c1 to c8). The
  scene's figures: the owner, the seven managers (people.js CAST), the critic and the inspector, the eight regulars
  c1-c8 (guests: GUEST_LOOKS 2, 10, 7, 3, 11, 20, 8, 12). New, from the same parts (no figure in the scene yet): Rita
  (grey bun, a rose dress, the waiters' milk apron), Uncle Ferdi (grey, a wood cap, a moustache, cherry dungarees),
  Victor (slicked ink hair, a moustache, a plum suit, a lime tie) and Gristle Burger's people in Victor's two colours
  (Dolores, Chef Baron in an ink toque, Mrs. Sharp, and Todd, Pip, Brick, Kyle and Sly in plum caps with a lime brim and
  plum tees), Bruno the grocer, Mrs. Okafor, the Gazette's reporter.
- Icons (`tools/blender/toyui_icons.py`, 27 pictures, 214 KB): modelled from primitives (with
  tools/blender/icons.py's helpers), each piece turned into a kit model before the render (`bake()`: its colour into
  `COLOR_0`, the occlusion baked across the whole icon into its alpha, the surface into uv.x, the kits' material): so a
  coin's star, a ribbon on a box, a face's eyes go soft lilac in their creases as the scene's do. Flat things (the coin,
  the star, the gear, the mood faces) stand turned left of the camera and tilted up towards the key (facing the camera
  full on they took half the key and mirrored the lilac horizon). Glossy, saturated, the rewards in the accents:
  `sun` (a gold body with a happy open face) and `moon` (gold, sleepy, a white twinkle; also for
  `assets/icons/ui-moon`), `chef` (the people kit's toque in the owner's milk and cherry, stretched 1.3 times in height
  and crowned with six cloth puffs: the bare part read as a cushion), `cash` (green notes, a stamp, a gold band), `coin`
  (gold, a raised star), `gems` (one brilliant-cut stone nearly side on: a thin table, a wide crown, a deep pointed
  pavilion, the classic diamond's one compact silhouette, its facets painted in three tones of the jewel violet by the
  key, a white sparkle: a cluster of stones read as a bow or an X at 26 to 32 px), `trophy` and `star`
  (gold), `calendar`, `daily` (a gold bow), `mail`, `gear` (new: the settings button), `gift` (cherry, a wide gold
  ribbon), `quest` (a green tick on a wood board), `lock`, `hammer`, `stopwatch` (a cherry case), `thumbup` (a green
  mitten, a white cuff) and `thumbdown` (cherry), `cloche`, `map` (the city: a round diorama tile with a little diner, a
  tree and a cherry pin), `up` (green), and the mood faces `m0` to `m4` in a scale that reads by colour alone (cherry,
  tangerine, gold, light green, green), with the people's eyes and blush.
- Items and dishes (`tools/blender/toyui_kit.py`, 35 pictures, 301 KB): the room sheets' rows rendered from the
  kits' own models where the thing is in the scene, staged as the game stands it, without their contact cards (cropped
  round a card, a picture came out small and the outlined card read as a smudge), and where a kit model does not say
  what it is at 48 px, the rendered copy is turned to its telling side and its telling part exaggerated (the kit itself
  untouched): `bench`, `sign` (the menu stand), `flowers` (`plant_flowers_pink`, its blossoms in the people's rose and
  larger: in cherry_lt they read red), `table` (`table_round`, `table_setting`, two `chair_diner_2`, the set turned 35
  degrees), `armchair` (`chair_diner_4`), `register` (from the cashier's side: big keys, a glowing amount, the drawer
  out with green notes and gold coins), `cake` (the case's counter cut away under its stand, the cake big under a
  see-through dome, strawberries round its top), `parasol` and `terrace` (`table_wood`, `chair_bistro`, `parasol`),
  `locker` (three side by side, the near one open with a hoodie inside), `coffee` (`coffee_machine` turned to the camera,
  a cherry cup under its spout with coffee pouring and steam), `app` (the kiosk turned to the camera, its tablet larger,
  a burger and a route by the map pin), `scooter` (`motor_vespetta`), `bag` (the food kit's), `helmet` (people.glb's
  `hat_helmet` with an ink lining and chin strap added for the picture: the bare shell read as a cap); Victor's `truck`
  and the tour `van` (the garage kit's) for the events' marks. Modelled where nothing in the scene shows the thing:
  `tray`, `pan`, `sneaker`, `tub`, `card`, `ledger`, `flyers`, `whistle`, `roller`, `uniform` (a chef's jacket under a
  mint apron on a hanger: the coat rack read as a pole). The dishes: the food kit built fine (`food.py --fine 3`), the
  `dish` camera, the plate a little smaller and cream under the food so the food fills the well (the burger's stack
  taller, its top bun lighter, sesame on it; the noodles brighter in a darker broth).
- The manifest (`tools/toyui/manifest.py` → `assets/toyui/ui.json`): `swap` (today's path → ours: 93 pictures stand in
  for today's), `preload`, and `made` (every picture with its size, bytes, what it replaces and what it is). One extra
  swap besides the groups': the hammer on a ruin's label over the scene (`fix/hammer`, the mini games' folder, but on
  the main view) is our general hammer.

Cost: 161 pictures, 1031 KB in all (the skin 67 and 244 KB, the portraits 32 and 271 KB, the icons 27 and 214 KB, the
items 27 and 224 KB, the dishes 8 and 77 KB), the two style sheets 67 KB, the manifest 38 KB, toyui.js 2 KB. What the
main view fetches by the time it is up (the phone, the standard state): with the flag 85 of our pictures (436 KB: every
skin part, decoded before the boot screen goes, and the first screen's pictures) and 110 KB of style sheets, manifest
and script, and none of today's interface pictures; without it, 17 of today's (279 KB). So the toy interface adds about
270 KB to the first screen; a window's pictures come when it opens, as today's did.

The screens. Finished in the toy language (phone 390 x 844 and desktop 1280 x 900, by day and at night): the main view
(the top bar, the room plaques and their counts, the name tags, the order, cooking, bill and angry bubbles, the tips, the
mailbox over the scene, the building work's timer, the event banner, the quest bar, Rita's gift, the mail button, the
bottom bar and the city button, the arrow over what to tap), every room sheet (at every level, a ruin's too), the
while-you-were-away card, the story cards, Rita's talk box, the mailbox (letters and reviews), a letter, the days card,
the daily gift, the events card, the crew card, the shop (the gems, the packs, the starter pack, the ad's stand-in),
settings, the toasts, the card when a room is repaired or renovated (and the restaurant's level). Their frames,
buttons, bars, pills and frames carry over to the mini games' windows, their offers and results, the city card and the
cook-off. What is left on those screens is the later steps' (listed below).

Left for step two (the mini games, `assets/ui4/scrub`, `cook`, `flyers`, `fix`: 113 pictures, 3.2 MB): their stages and
sprites, the tools shown on a ruin's sheet (the washer's gun, the coin roll, the frame, the valve, the mower, the
rustbucket scooter, the found tin), the offers' heads (the clipboard, the spatula, the megaphone, the flyer), the grade
stamps. Left for step three (`assets/ui4/duel`: 22 pictures, 533 KB; `assets/story`: 5 pictures, 235 KB): the city's map
(720 x 1080, 215 KB, the city card; the most out of place: a painted photo-real map in a toy frame), the cook-off's arena
(720 x 1080, 90 KB), the pins, the tickets, the skills' and the stats' icons (also in the crew card's rows), the story's
illustrations (768 x 512: `letter`, `diner`, `rival`, `smash` in the story cards, `away` in the while-you-were-away card;
painted scenes with today's painted people in a chrome frame next to our toy Uncle Ferdi: they clash most after the map).

### What is still not ours under the flag

An inventory of every mesh in the main scene under `?look=toy`, by where its geometry comes from (every kit's nodes, every
primitive geometry, our merged meshes), over the built-up game (the standard state, couriers riding on every motor tier,
the bags, the truck coming and parked, the van, the critic, the star, the inspector, mail, a room being worked on, night)
and over a new game stepped up item by item (the ruins, their clearing, every level of every room, dirty tables, tips,
plates): the scripts are in the look-dev folder (`vehicles/inv-*.js`).

- Effects that stay code-built, in the toy material and the palette: the confetti of a finished room (box primitives) and
  the glow discs round the lamps at night (MeshBasic, additive, as before).
- Nothing else in the 3D scene: since the food kit (2026-12-04) the dishes plated, carried, on the pass and left on the
  tables, the food on the stations, the bags and the dish signs are ours (the signs' pictures are discs in a toy material
  with our own rendered dish on them, `assets/toylook/sign-<dish>.webp`), as are the vehicles, the mailbox, the tips, the
  scaffolding and its tape, the dust puffs and the next station's ghost; the room slab under each floor (a primitive never
  seen) is gone. The inventory run again on the finished work (`food/tools/inv-food-*.js` in the look-dev folder: also
  every station of a kitchen at level 5, a full hall eating every dish, plates on the pass, dirty tables, bags, waiters,
  cooks and couriers carrying, a new game stepped through every dish's unlock) finds exactly these two effects.
- The interface (HTML over the scene): since 2026-12-05 its skin, every portrait, the general icons, the room sheets'
  items and the dish pictures are ours ("The interface as built"). Still today's: the mini games' pictures (step two),
  the cook-offs', the city's and the story's illustrations (step three). The food kit's icons
  (`assets/toylook/icon-*.webp`) are not used: the interface's dish pictures are rendered for it from the same kit
  (`assets/toyui/dishes/`, closer, at 40 degrees, richer).

### Checks to repeat after every step

- Today's look is unchanged: the old look in the worktree against `git archive origin/main`, people and plates
  hidden and the clock stopped, differs in 0 pixels (full view, dining hall, kitchen, cashier, entrance, office, staff
  room, terrace, bay at levels 0 and 3, every room at its top level, night, low tier, phone; since the surroundings' kit
  also the street, the alley and the four back rooms in ruins with their junk). Run the shots one at a
  time: a single stray pixel can differ between two runs of the same checkout, so compare main against main first.
  Without the flag none of the toy look's files is requested (`performance` resource entries). After the people: full
  view, dining hall, kitchen, street and low tier 0 pixels; without the flag neither people.js nor people.glb is
  requested, with it not one of today's character files is.
- The people: `tools/blender/people_build.sh` (the build and `people_check.py`) passes and rebuilds byte-identically.
  Hiring, staff leaving (the sim has no firing or shifts: removed from `G.staff` by hand), guests arriving and leaving,
  every guest of note and the tour van, the managers, the builder, the owner cooking, couriers riding out, and the mini
  games (they show people as pictures) run under the flag with nothing in the console. Memory with people coming and
  going (seven rounds of 90 s, about 1,300 guests through, staff hired and leaving, the events, couriers on their motors):
  the geometries level off at 223 to 224, the textures at 245 and the heap at about 41.7 MB (today's toy look over the
  same: 211, 429 and 46.9 MB).
- After the vehicles: today's look against main, 0 pixels in the full view, the bay (level 0), the street, the low tier
  and a state with the bay done up, its couriers' motors parked and Victor's truck parked across the street (today's
  motors and truck in the picture; couriers riding cannot be frozen: today's motors bob and turn their wheels with the
  frame's time). Without the flag neither garage.js nor garage.glb is requested; with it neither today's car kit
  (kit-cars.glb) nor the courier game's vehicles.glb is, couriers, the truck and the van included.
  `tools/blender/garage_build.sh` passes and rebuilds byte-identically; the other kits' checks and people_check pass
  and their files are unchanged. Memory over eight rounds of 60 s (an event each round, the truck coming and parked or
  the van, the motors' tier changed every round so every motor is dropped and made again, a courier hired or leaving, a
  room worked on with its scaffolding and dust): the geometries level off at 203, the textures at 251 to 253 (a bone
  texture per skeleton), the heap at 39.6 MB, the programs at 15. Cost, 8 s after the setup with the people in, toy
  look before the vehicles against after (medium; low): the standard full view 465 draws and 282.7k triangles against
  433 and 286.9k (305 and 149.4k against 287 and 150.8k: the room slabs gone, the mailbox one draw, the tips one piece;
  the people vary by up to 2k); the bay at level 5 with five couriers' motors parked (the top tier) 548 and 277.9k
  against 316 and 264.7k, the motors alone 225 draws and 34.2k against 15 and 19.9k (low: 258 and 111.9k against 147
  and 105.0k, the motors 115 and 17.2k against 10 and 10.1k): a motor is three draws (two on low) and about 2k
  triangles against today's 45 and 3.4k; the street with the truck parked and the van at its stop 500 and 354.1k
  against 466 and 362.8k (low 221 and 137.8k against 208 and 143.8k), the truck 16 draws and 5.5k against 3 and 8.3k
  (low 9 and 2.8k against 2 and 4.2k: more triangles than today's while it is on screen), the van 10 and 4.2k against 3
  and 4.5k, the mailbox 11 and 0.3k against 3 and 1.2k. Shader programs unchanged (13 in the full view; the motors use
  the people's skinned kit program).
- After the food: today's look against main, 0 pixels in the full view, the dining hall, the kitchen, the bay and the low
  tier (one shot at a time, `wire/freeze.js`). Without the flag none of the food kit's files is requested (meals.glb, the
  sign pictures, food.json); with it, today's food kit (kit-food.glb) isn't either while every kit loads, and with
  meals.glb blocked today's food comes back (and kit-food.glb is fetched) with nothing in the console.
  `tools/blender/food_build.sh` passes and rebuilds byte for byte (the kit, the sign pictures, the icons and food.json);
  the other kits' files are unchanged. Cost, toy look before the food against after (8 s after the setup, the people in;
  they vary by a couple of thousand triangles: compare the groups): the standard full view (the kitchen at level 3, five
  stations, no plates out) medium 432 draws and 286.2k triangles against 403 and 284.6k, low 288 and 151.9k against 274
  and 151.0k; the kitchen alone 50 draws and 34.4k against 24 and 34.5k (low 31 and 17.7k against 18 and 17.8k): a
  station is two draws (body and card, its food and sign merged in) and its picture, against today's two to six food
  meshes, the post and the picture, at about the same triangles. 11 shader programs against 13 (medium; low 18 against
  22). A full hall (the kitchen at level 5 with all eight stations, 30 guests eating every dish, 10 dirty plates, 8 plates
  on the pass, 6 bags, 13 people carrying: food/tools/s-cost.js): medium 979 draws and 516.7k triangles against 689 and
  507.5k, the plates, dirty plates and bags alone (the `dyn` group) 258 draws and 48.6k against 48 and 42.6k (30 of
  those 48 the food: a body, a card and the shadow pass for each of the ten kinds; the rest the tips), the kitchen 86
  and 42.5k against 36 and 43.7k; low 569 and 254.6k against 438 and 246.2k (`dyn` 132 and 24.4k against 30 and 16.8k).
  14 programs in both (the kit material and the card instanced). The instanced meshes are culled by kind: if one plate
  of a kind is on screen, all of that kind are drawn. Memory over seven rounds of 90 s of the live game (the kitchen at
  level 5, the app and three couriers: about 70 guests served, 70 tables cleared and 10 to 17 orders delivered a round;
  food/tools/s-mem.js, which also unblocks the line the shot's setup leaves blocked): the geometries level off at 210
  (before the food, under the flag, they grew by about 110 a round, 298 to 960: today's dirty plates make three new
  sphere geometries each), the heap 38.2 to 41.6 MB (before: 40.3 to 47.2), the programs at 16; the textures rise as
  before the food (244 to 335 against 247 to 323: a bone texture per pooled person; the food's own are the eight sign
  pictures, loaded once). The cook game, the scrub game and the cook-offs' city (a branch's dish chips) open under the
  flag with nothing in the console.
- Cost in the full view (the standard state: the bay at level 0), toy against today's look. Medium tier: 385 draw
  calls against 1075, 228.5k triangles against 145k, 12 shader programs. Low tier: 257 against 606, 125.7k against 72k.
  (The people in the shot vary from run to run by a few draws and up to 2k triangles: compare the groups.)
  These hold no people: today's characters are fetched after the measure (makeChar is asynchronous), ours are made at
  once, so with the people it reads 466 draws and 283.1k triangles (medium). Like for like, 8 s after the setup with the
  standard state's 34 people in both: medium 466 draws and 283.1k triangles against 581 and 283.2k with today's
  characters (the people alone 85 and 56.2k against 200 and 56.2k), low 306 and 149.6k against 373 and 153.4k (51 and
  24.8k against 118 and 28.6k); the phone (390 x 844) medium 403 and 262.1k against 517 and 271.0k, low 243 and 128.7k
  against 308 and 140.1k. A head: 952 triangles with its blob against 859, 1.97 meshes against 3.79; ours are culled off
  screen (today's never are), which gives back the few more triangles a head. 13 shader programs (the kit material
  skinned). The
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

- After the interface's skin and pictures (2026-12-05): today's look with the interface ON against `git archive
  origin/main` (the look-dev's `ui1/wire/shotui.sh` with `freeze-ui.js`: the opening cards gone, the clock stopped,
  people and plates hidden, the CSS animations and transitions off, the toasts hidden, and what differs from run to run
  by chance in either tree hidden the same in both: the tips' amounts, the income's running average, the bubbles over
  the guests who happened to arrive, the rooms' counts of them), one shot at a time, each tree twice: the phone's main
  view 0 differing pixels (main against main: 901, the income plate's 1-pixel jitter), the desktop's main view 0 (main
  against main 898), the phone's kitchen sheet 0 against one of the two main runs (main against main: 34 pixels of at
  most 3 levels on the edge of a round badge's border, the browser's antialiasing; the worktree's two runs equal each
  other); with the interface off, the full view 0 (main against main 0). Without the flag the only file of the toy look
  requested is `toy.js`, as before: no `toyui.js`, style sheet, manifest or picture of `assets/toyui`. With it, none of
  today's pictures that have one of ours is requested (a click-through of every room sheet, the mailbox, every window:
  `ui1/func.mjs`). Every room sheet opens from its label and closes with its X, an item is bought, the quest claimed, a
  letter collected, the mailbox's tabs switch, every window of the bottom bar, the daily gift, settings and the days
  card open and close, with nothing in the console but a missing favicon (in both looks). `tools/toyui/skin.py`
  rebuilds byte for byte; the Blender pictures rebuild pixel for pixel (EEVEE here), webp byte for byte. The kits and
  their sources are unchanged; `people_check.py` passes.
  After the fix pass (2026-12-05: a face of its own for every portrait, richer icons in the interface's accents, clearer
  items and dishes, the top bar's cells): `tools/toyui/build.sh` end to end in 10 min 17 s (20 cores, nothing else
  running); its icons, dishes and skin came out byte-identical to the pictures made before it by separate runs, and a
  second render of the portraits, items and dishes gave the same bytes again (32, 27 and 8 of 8). Today's look against
  main, interface on, one shot at a time: the phone's main view 0, the phone's kitchen sheet 0, the desktop's main view
  0, the interface off 0 (the noise between runs of the same tree, either tree: 898 pixels on the desktop's Daily button
  in one run of four, one pixel one level apart on a round badge's edge on the phone in some runs). The click-through
  under the flag passes again with nothing in the console but two 404s the logger filters as the favicon or a web
  font (in both looks); without the flag no file of the toy
  interface is requested.

### Open points

- Seated diners and chairs: our people are narrower than today's (a 0.68 m head and a 0.38 m body against today's 0.9 m
  head) and sit with their legs straight out under the table, so most of a chair's back and seat shows round a diner;
  people and furniture are now at one scale. A chair turned away from the camera still hides behind its sitter's head.
- The people: the rig has hips, shoulders and a neck but no knees or elbows (a vinyl toy's joints): seated legs stick
  straight out, the arms reach forward stiffly to work, and a hand cannot rest on a counter above the shoulder (the
  kitchen's and the cashier's tops are at 0.62 to 0.7 m, the shoulders at 0.555 m; behind the counter it does not show).
  A skirt, a dress and the waiter's apron are rigid on the body: when a leg swings forward or sits, it comes out through
  their front. The hats have ten sides to the heads' sixteen, so they sit 6 to 10 cm off the skin (chunky, toy-like); a
  hat over hair that would poke through swaps the style (`hat_hair`). Faces at the full view are two-pixel eyes; the
  heads are 16-sided, so their outline shows a few facets zoomed right in. Staff faster than 5 m/s (every upgrade bought)
  outrun the walk's pace (capped at 3.5 times) and slide a little. People still overlap each other where the sim sends two
  along the same route at once, and some routes pass a table's edge or a lamp post: the floor plan's, as today. The
  courier wears his helmet on foot too. The owner follows his portrait on the office button (you.webp), not today's
  blue-capped figure (Kenney's male-c); Uncle Ferdi himself appears only in pictures.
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
  are shallower); the stations' bodies hide behind the pass and only their tops tell them apart (with their food and
  signs they now read apart from the hall); the ice-cream bar
  has no glass (the kit material is opaque, a glass lid would hide the tubs); the wall cabinets' light strip and the
  doner's and pizza oven's glow barely show at night.
- The kitchen goes up to level 5 in the game (`MAXLV`); its furniture at 5 is level 4's.
- Entrance and cashier: the menu board hangs where today's does, on the wall facing the terrace, whose face the camera
  never sees (today's board was never visible either); the left wall over the benches would show it. The cashier's
  plant stands behind the dining hall's wall from this camera (as today's). The queue's posts have six sides (their
  feet read as hexagons close up). The cakes in the case are the front kit's (today's food kit's cost a thousand
  triangles each), not the food kit's. The routes into the cashier cross the counter's end and the cake case (as
  they cross today's counter and floating glass box: the floor plan is unchanged), and those into the line cross
  between the posts, so there is no rope. At levels 1 and 2 the rooms cost more triangles than today's (see the
  checks). Customers stand about in the entrance in the standard screenshot: the shot's setup empties the guests but
  not `G.queue` and `G.regs`, which then hold stale ids and block the line (in today's look too).

- The back rooms: they cost about twice today's triangles there (see the checks), though a tenth of the draws. The
  terrace's chairs have three tiers for today's four parasol steps (the top two share `chair_bistro_3`). The office's
  television, the staff room's television and plant, the bay's tyres stand behind walls from this camera, and the bay's
  kiosk and the office's plant mostly do (as today's); the owner's chair is mostly under the owner. The right string
  light post stands in the alley's planter (where today's pole stood). The uniform and helmet racks are small and busy
  from this camera. The courier bay looks empty until couriers are hired; then our motors park there (the garage kit).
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
  in the sky's lilac. The cars are our own toy cars, not today's car kit, and so are the truck and the van (the garage
  kit: chunkier and more detailed than the two parked cars, in the same language; the cars were left as they are).
- The festoon (20 cm bulbs, a deeper sag, pennants) reads as a festoon in the full view now, though still a thin one;
  at night the bulbs are clearly lit. The glow discs round the lamps at night are the one thing outside the toy material
  (MeshBasic, additive, as today's lamp spheres), hidden by day.
- A ruin's junk costs about three draws a piece, as today's pieces did (a ruin is a passing state).
- The food: a plate is 0.3 m across, so 9 to 21 device pixels on a phone zoomed in and about 4 in the phone's default
  view (30 m high on 390 px) or 6 in the desktop's full view: there the kinds are told apart only by their colour and
  bulk (a brown-gold dome, a red-dotted disc, a mint bowl, a cherry basket, a pale board, a tall coupe); the hot dog and
  the dürüm (both long and tan, lying on a milk plate) are the closest pair, and the dürüm reads as "a wrap" rather than
  as döner (the spit on its station says döner). From the dining close-up (8 m view) down every dish reads as itself.
  The game shows a dish whole while it is eaten and takes it away when the guest gets up (as today: no half-eaten
  state). The dirty plate is one model whatever was eaten (the sim keeps no dish for a dirty seat): a sushi or pizza
  guest leaves a round plate too. A waiter clears a table without carrying the plates off (the sim's clearing carries
  nothing, as today). A carried dish rides 7.5 cm further out and 11 cm lower than the hold point, so its back half lies
  between the mittens' fronts and its rim 1 to 7 cm inside them: held, not gripped (the arms have no elbows). A bag
  vanishes when its courier mounts (the rider is the motor's; the motors' boxes are closed). The dish signs' pictures
  read from about an 8 m view down; in the full view a sign is a cream disc with a cherry rim. The signs face the camera
  (45 degrees round, leaning back 14): a turned camera would see them edge-on. The pictures for the signs and the icons
  are rendered from the kit built with three times the sides (food.py --fine 3), so they are rounder than the game's
  low-poly dishes. The fillets on the fryer's tray read as fish only from close up (a tail); the cheese on the grill's
  patty is a small fan that shows its facets. The food on the stations is part of the station's merged mesh: it can't
  change while it cooks (a patty doesn't brown, the pizza doesn't go in the oven).
- The vehicles: the courier's legs stick straight out at the seat's height and his hands reach only 0.23 m forward (the
  people's `drive`, a vinyl toy's joints), so every motor puts its leg shield right in front of his soles and its grips
  close behind the shield: a step-through toy scooter, with a short reach and a tall shield, rather than a real one. The
  rider's head (0.86 m with the helmet) hides most of the motor's front and seat from above while he rides: the tiers are
  told apart mostly by the colour of the body and the box round him. The motors keep `makeBike`'s riding without its lean
  and springs (they do not show at this zoom). The truck and the van are built only as this camera sees them (they always
  face -x in the street): the truck's hatch, awning, menu and lettering are on its +x side, the van's guests on its +x
  windows, their -x sides plain; a camera that turned would see that. The truck costs more triangles than today's while
  it is on screen (it casts its shadow on the road: without it, it looked pasted on), far fewer draws. The burger on its
  roof is a sign (a burger mascot with a
  scowl), in the food's colours, as the brief asked, not the food kit's. The van's guests are flat stickers in its windows
  (the kit material is opaque: no see-through glass); they do not get out of the van: the tour's guests walk in from the
  van's stop, as today. The wheels turn (the skinned parts) but the truck and the van do not steer. A bone texture each for a
  motor, the truck, the van and the mailbox (one per skeleton, as each person has). The confetti stays code-built boxes (in the
  palette now) and the lamps' glow discs stay MeshBasic, as before.

- The interface: the portraits' faces are portrait-only (the scene's figures keep the kit's one face: at 30 to 70 pixels
  a metre it is all that shows); a character is recognised by its expression, its marks, its hair, hat and clothes,
  not by a likeness: the toy heads are all one shape. Gristle Burger's five in their plum caps (Todd, Pip, Brick, Kyle,
  Sly) are told apart by their faces (a cocky grin, bubble gum, a grimace and a plaster, freckles and a smirk, a sleepy
  smirk under a pencil moustache) more than by their looks. Mrs. Okafor's head wrap is one tangerine colour (today's
  is patterned). Rita and Uncle Ferdi, Victor and his people, Bruno, Mrs. Okafor and the reporter are new figures (no
  figure of theirs walks in the scene). Items: the coffee machine still reads as a machine with a hot cup more than an espresso
  machine (the kit's body is a mint box), the kiosk stays tall and thin, the cake dome's rim reflects lilac, the ice
  cream is pale pastel on chrome, the dürüm's lettuce hangs over its smaller plate. Icons: softer highlights than
  today's painted ones; the map is a simple diorama next to today's detailed island. Under the pictures' rig chrome reads lavender and mint_lt a pale blue (the world's lilac ground fills
  everything below about 20 degrees: a look-dev decision for the next steps); `TL.mat` pieces get no occlusion unless
  a script bakes it (toyui_icons.py's `bake()` could move into the look module). Pressing a button sinks it 2 px in place (today's moved what was under it 3 px
  down while pressed). The skin's 67 parts and the first screen's pictures (about 330 KB) are decoded before the boot
  screen goes. `toyui_look.camera()` adds a new set of lights each call (one camera a scene: the scripts drop it and its
  lights before making another). The food's own palette is not in `toyui_look.lin()` (toyui_kit.py reads it from
  food.py for its pan's patty).

### Roll-out order

Done: the interface's skin and core pictures (2026-12-05, step one of three: the skin, the portraits, the icons, the
items, the dishes; every screen but the mini games', the cook-offs' and the city's own pictures and the story's
illustrations); the people (2026-12-04); the vehicles (the couriers' motors, Victor's food truck, the tour van) with the mailbox by
the door, the tips, the scaffolding, the dust puffs (2026-12-04); the food (every dish plated, carried, on the pass and
left on the tables, the food on the stations, the delivery bag, the dish signs with pictures rendered from our food;
2026-12-04). Remaining: the interface's step two (the mini games' stages, sprites and tools: `assets/ui4/scrub`, `cook`,
`flyers`, `fix`) and step three (the city's map and pins, the cook-off's arena and its skills' and stats' icons, the
story's illustrations), each its pictures added to the manifest (`tools/toyui/manifest.py`), no code changes.
