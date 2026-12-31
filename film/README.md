# The Last Lamplighter

An original 11-second 3D short (1280x720, 24 fps, one continuous shot), built in Blender entirely from code.

**Story:** Pip, a small lamplighter with cloth wings, glides over a sea of clouds, through a giant brass orrery, lands, raises a lantern, and relights its dead sun.

| File | What it is |
|---|---|
| `the-last-lamplighter.mp4` | The finished film |
| `scene.blend` | Open in Blender 5.3+ to edit |
| `build_scene.py` | Builds the set, character, lights, animation and camera |
| `make_audio.py` | Synthesises the soundtrack |
| `finish.sh` | Adds glow, fades and sound with ffmpeg |

## Rebuild

    pip install bpy numpy
    python build_scene.py --range 1-264 --out frames --samples 14     # add --scale 150 for 1080p
    python make_audio.py score.wav
    ./finish.sh frames score.wav the-last-lamplighter.mp4

## Prompt to make your own

> In Blender, build an original [length]-second scene: [who] does [what] in [where], ending on [payoff].
> Start from an empty scene and work in this order. After each step, look at it through the camera and fix anything that looks wrong.
> 1. Set: [the one big landmark], plus something far away for scale. Simple shapes first, then detail.
> 2. Character: an original design with a clear outline, one bright accent colour, and [prop].
> 3. Lighting: one cool light from behind, one warm light that belongs to the story.
> 4. Camera: one continuous shot. Start wide, follow the character, finish low on the payoff.
> 24 fps. Check a rough low-resolution pass of the whole motion before the final render.
