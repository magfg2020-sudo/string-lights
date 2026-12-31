# String Lights and Garlands

A free Blender add-on: click from wall to wall and the lights hang. Bulbs, fairy lights, paper lanterns, icicle lights, bunting and fir garlands.

![A house at dusk with bulbs across the terrace, icicle lights at the roof, a garland around the door and a lit fir tree](docs/hero.jpg)

## Install

Blender 4.2 or newer.

1. Download [`string_lights-1.0.0.zip`](release/string_lights-1.0.0.zip) (don't unpack it).
2. Drag it into Blender, or use *Edit > Preferences > Get Extensions > ⌄ > Install from Disk*.

## Use

1. Press **N** in the 3D Viewport and open the **Lights** tab.
2. Press **Hang by Clicking** and click from point to point.
3. Press Enter. Style, slack, spacing, size and colours can be changed at any time.

| Button | What it does |
|---|---|
| Hang by Clicking | Click on walls, roofs or poles; the line hangs between the points. Backspace goes one back, Space begins a new line, a click on the first point closes a ring, Enter finishes. |
| Wind Around Selected | Winds a line around trees, poles and columns from bottom to top. The distance between turns is in the box at the bottom left. |
| Along Curves or Edges | Follows the selected curves, or the selected edges in Edit Mode. |
| Hang Differently | Other angles and lengths of the pieces. |
| Same for All Selected | Gives the settings of the active line to the others. |
| Make Plain Mesh | Ends the settings, to model on by hand. |

![Six styles: bulbs, fairy lights, paper lanterns, icicle lights, bunting, fir garland](docs/styles.jpg)

Set *Play* to *Twinkle* or *Running* and the lights move when you play the animation:

![Bulbs with running light and twinkling coloured fairy lights](docs/play.gif)

## Good to know

- The lamps glow, but in Eevee they light up their surroundings only a little. For a bright wall add some light objects, as in the picture at the top. In Cycles the glow lights the scene, with some noise.
- To change the speed of the blinking, edit the *Speed* node of the material *String Lights Light*. A smaller number after `frame /` is faster.
- The lines do not notice objects between two points. Click one more point where a line would run through something.
- *Wind Around Selected* works with meshes. It stays outside of gaps between branches.
- A fir garland has about 2,500 faces per metre at Detail 2. Use Detail 1 in the background.
- The points cannot be moved later. Delete the line and click again.
- Put your own material in the slots (wire, light, cloth, green) and it stays when you change settings.
- Sizes assume real units: 1 Blender unit is 1 m at the default unit scale.

The other things in the picture come from free add-ons too: [Roofs](https://github.com/magfg2020-sudo/roofs), [Doors and Windows](https://github.com/magfg2020-sudo/doors-windows) and [Scale People](https://github.com/magfg2020-sudo/scale-people). More of them: [Railings and Fences](https://github.com/magfg2020-sudo/railings-fences) and [Books on Shelves](https://github.com/magfg2020-sudo/books-on-shelves). New: [Paths and Paving](https://github.com/magfg2020-sudo/paths-paving) lays cobbles, bricks and slabs. New: [Curtains and Blinds](https://github.com/magfg2020-sudo/curtains-blinds) hangs curtains at your windows.

Want to build it with Geometry Nodes? [String lights and hanging cables](https://magfg2020-sudo.github.io/people-silhouettes/string-lights.html), with a free .blend file.

## Tests

`bash test/run.sh` builds the zip and runs all tests in two Blender versions, with real mouse clicks. The paths to Blender are at the top of `run.sh`.

The code was written with the help of AI. License: GPL-3.0-or-later. Found a fault? [Open an issue](https://github.com/magfg2020-sudo/string-lights/issues).
