# Real anime-style 2D animation: setup and honest requirements

## Current state
The default documentary renderer makes edited documentary scenes from photos/illustrations, camera moves, overlays, subtitles and audio. The optional procedural character overlay is only a rough blocking preview. It is disabled by default and is NOT anime-quality animation, accurate lip-sync, or AI video generation.

## What a real anime workflow needs
A finished anime scene needs all of the following:
1. **Character design references**: one consistent model sheet per character (front/side/3-quarter, clothes, hair, colours).
2. **Scene artwork**: background and character layers or a generated scene image for each shot.
3. **Motion source**: a rigged 2D puppet with keyframes, hand-drawn frame sequence, or an AI video-generation service that accepts image + motion prompt.
4. **Dialogue timing**: voice audio plus per-character dialogue intervals; phoneme/viseme timing is needed for accurate lip-sync.
5. **Rendering**: composite the animated frames, dialogue audio, ambience, music and subtitles into MP4.

## Two workable routes

### Route A — proper AI video generation
Connect a provider that officially supports image-to-video or text-to-video through a documented API. It needs:
- provider account;
- API key stored in GitHub repository **Settings → Secrets and variables → Actions** (never paste the key into source code or chat);
- available credits/quota and an API plan that permits automated use;
- a provider/model that supports the required duration, aspect ratio and image references.

The project must not assume a provider, invent an endpoint, or promise free/unlimited generation. Provider selection is required before implementation because request format, pricing, limits and reference-image support differ.

### Route B — rigged 2D animation without a video API
Prepare transparent layered PNG assets for each character (head, eyes, mouth shapes, torso, upper/lower arms, hands, upper/lower legs, feet), plus backgrounds. The project can animate those layers with keyframes. This avoids per-render video API charges but requires the artwork and rigging work; it will not automatically invent polished anime art from any arbitrary script.

## What to put in this repository
- `assets/characters/<character_id>/model_sheet.png`
- `assets/characters/<character_id>/layers/*.png` (transparent layers)
- `assets/backgrounds/<scene_id>.png`
- `assets/voice/<scene_id>.wav` (optional separated dialogue)
- `inputs/script.json` with scene prompts, character IDs, actions, emotions, dialogue speaker and timing.

Do not put API keys in JSON, scripts, commits, or screenshots. Use GitHub Actions secrets.

## Test plan
1. Render a 10–20 second draft with one character and one background.
2. Check face identity, body movement, expression, mouth timing and frame continuity.
3. Add two-character dialogue only after the first test works.
4. Render the full story in draft quality, inspect it, then run final 1080p.

## User action needed
To build the proper AI-video route, choose the provider and add its API key as a GitHub Actions secret. To build the rigged route, upload character model sheets and separated transparent layers. Until one of these inputs exists, the repository cannot honestly produce genuine anime animation.
