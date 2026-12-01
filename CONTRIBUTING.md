# Contributing

Thank you for helping. Bug reports, new example places, fixes and docs are all welcome.

## Before you start

- Read the [README](README.md) and [SKILL.md](SKILL.md). The skill is driven by one command, `bin/pf`.
- Run `bin/pf doctor` and check what your machine can do (Blender, GPU, ffmpeg, Chrome).
- For anything larger than a small fix, open an issue first so we can agree on the approach.

## Layout

| Folder | What it holds |
| --- | --- |
| `bin/pf` | the command line |
| `engine/` | the Blender scene builder |
| `viewer/` | the Three.js viewer that `pf web` writes |
| `tools/` | map, photo and helper scripts |
| `compute/gpu.sh` | rented (Vast.ai) or SSH render machines |
| `examples/lotus-tower/` | the worked example |
| `references/` | notes the skill reads |

## Making a change

1. Fork the repo and make a branch from `master`.
2. Keep the change focused. One fix or feature per pull request.
3. Test it:
   - `bin/pf build <project>` must run without errors (it renders nothing, so any machine can run it).
   - If you touched the viewer, run `bin/pf web <project>` and `bin/pf shot <project>` and look at the screenshot.
   - If you touched rendering, say in the pull request where you rendered (local GPU, CPU, Vast.ai or SSH).
4. Open a pull request and fill in the template.

## Rules for content

- **Map data** comes from OpenStreetMap. Keep the attribution.
- **Models, textures and photos** must be CC0, CC-BY or similar, and listed with their source and licence in `assets.default.json` or the project's `assets/assets.json`.
- Photos found with the opt-in web search (`refs/web_*`) are for reference only. Never commit them.
- Never commit a `.env` file, an API key or an SSH key. `.env.example` shows the names only.

## Style

- Python: standard library first, small functions, clear names.
- Docs: plain, short sentences.

By contributing, you agree that your work is released under the [MIT licence](LICENSE).
