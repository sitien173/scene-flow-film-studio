---
description: "Scaffold a new film-studio project, verify gflow auth, probe Flow host lane, and create production.json."
argument-hint: "<film-folder> \"<title>\" [--aspect 16:9|9:16] [--audio-mode native_dialogue|voiceover_post|silent_strip]"
---

Initialize a new `film-studio` project. Arguments: $ARGUMENTS

1. Load the `film-studio` skill (`skills/film-studio/SKILL.md`) and follow Stage 0.
2. Ask for any missing intake field (`aspect`, `audio_mode`, `captions`, target runtime, premise). Never assume silently.
3. Verify `gflow auth status` and `gflow credits user --json`, create or reuse the Flow project via `gflow project create`, and probe the final host URL to set `lane` (`A` on `labs.google` or `B` on `flow.google.com`).
4. Run `python3 "<skill>/scripts/new_film.py" "<film-folder>" --title "<title>" ...` and report the initialized path, detected `lane`, and next command `/film-studio:script`.
