# AI Anime Video Setup (Runway Dev)

The repository now has an optional `ai_anime` render path using Runway Dev's Kling video API.

## 1. Create an API key
1. Open https://dev.runway.com/ and sign in.
2. Create a project API key and add credits to its balance.
3. In this GitHub repository, open **Settings → Secrets and variables → Actions → New repository secret**.
4. Name the secret exactly `RUNWAYML_API_SECRET` and paste the key as its value. Never put the key in script.json or commit it to Git.

## 2. Start a small test
1. Open the **Actions** tab.
2. Choose **AI Documentary Maker** → **Run workflow**.
3. Set **Visual engine** to `ai_anime`.
4. Choose `kling_4_flash` for the lower-cost 720p test.
5. Choose 5 seconds per scene for the first test.
6. Keep the script very short (ideally 1–2 scenes) so the API cost stays controlled.
7. Start the workflow and download the `documentary-video` artifact when it succeeds.

## 3. Cost warning
Kling 4.0 Flash is listed at about $0.094 per generated second; standard Kling 4.0 is more expensive. A 5-second clip is therefore about $0.47 on Flash, before any taxes or currency conversion. Each scene currently generates one clip of the selected duration. The workflow does not promise free or unlimited generation.

## 4. Current implementation limits
- This is a first AI-video integration, not a finished studio-grade anime editor.
- It creates one AI-generated clip per scene, then joins the clips.
- If `inputs/voiceover.mp3` exists, it is muxed as the narration track. The current version does not yet force character mouth movements to match that exact narration.
- Character descriptions can be supplied in the top-level `characters` object in `inputs/script.json`, and scene names can be listed in each scene's `characters` array. Repeating those descriptions helps prompt consistency, but does not guarantee perfect identity across clips.
- Generated video length is currently scene count × selected clip seconds. Keep the test script short and check the voiceover length before a full render.
- The original 2D documentary and Blender render paths remain available.

## Example character data
```json
{
  "anime_style_prompt": "Mature Japanese 2D historical anime, consistent character designs, hand-painted backgrounds",
  "characters": {
    "Raghu": "young lean Indian villager, short black hair, ochre kurta",
    "Mohan": "stockier Indian villager, round expressive face, faded blue kurta"
  },
  "scenes": [
    {
      "narration": "Raghu runs through the forest as the fire spreads.",
      "action": "Raghu runs between trees, glances back in fear, and stumbles to a stop",
      "characters": ["Raghu"],
      "emotion": "fear, wide eyes, tense breathing"
    }
  ]
}
```
