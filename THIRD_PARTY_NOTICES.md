# Third-Party Notices

This repository bundles the upstream skills listed below. Each bundled folder comes from the upstream repository at the recorded commit. Local adaptations are documented under Notes.

## License Files

| File | Covers | License |
|---|---|---|
| `LICENSE` | Repository content not listed below | Apache License 2.0 |
| `LICENSE-gflow-cli` | Bundled `skills/gflow-cli` and `skills/video-production` skills | MIT License, Copyright (c) 2026 Flavio Oliva (ffroliva) |

## Bundled Skills

| Skill | Local Path | Source URL | Commit | License |
|---|---|---|---|---|
| `gflow-cli` | `skills/gflow-cli` | https://github.com/ffroliva/gflow-cli/tree/5bb04c0da3eb8928389285d634d21a9cc1792e62/skills/gflow-cli | `5bb04c0da3eb8928389285d634d21a9cc1792e62` | MIT License, see `LICENSE-gflow-cli` |
| `video-production` | `skills/video-production` | https://github.com/ffroliva/gflow-cli/tree/5bb04c0da3eb8928389285d634d21a9cc1792e62/skills/video-production | `5bb04c0da3eb8928389285d634d21a9cc1792e62` | MIT License, see `LICENSE-gflow-cli` |

## Notes

- Three repository-relative documentation links in `skills/video-production/SKILL.md` (`../../docs/CONFIGURATION.md`, `../../KNOWN_ISSUES.md`, and `../../docs/MOVIE.md`) point to canonical `https://github.com/ffroliva/gflow-cli/blob/main/...` URLs so links resolve inside standalone plugin installations. All other bundled files match upstream commit `5bb04c0da3eb8928389285d634d21a9cc1792e62` byte for byte.
