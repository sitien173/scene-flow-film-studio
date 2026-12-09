---
description: "Scaffold a new film-studio project, check nov.ai balance, pin models in models.json, and create production.json (Stage 0)."
argument-hint: "<film-folder> \"<title>\" [--aspect 16:9|9:16] [--audio-mode voiceover_post|native_dialogue|silent_strip] [--max-vnd N]"
---

Initialize a new `film-studio` project. Arguments: $ARGUMENTS

1. Load the `film-studio` skill (`skills/film-studio/SKILL.md`) and follow Stage 0.
2. Ask for any missing intake field (`aspect`, `audio_mode`, `captions`, target runtime, premise, and `--max-vnd` if running in `autonomous` mode). Never assume silently.
3. Read nov.ai MCP tool schemas from the harness, call `get_balance` to verify account access and VND balance, call `list_models` to choose video, image, and (for `voiceover_post`) voice models (pick a voice model and a `voice_id` that support the dialogue language), call `get_model` per model with a pinned `server_id` (never `"auto"`), and write `<film-folder>/models.json`.
4. Run `python3 "<skill>/scripts/new_film.py" "<film-folder>" --title "<title>" ...` and report the initialized path, pinned models, VND balance, and next command `/film-studio:script`.
