# Security policy

## Supported versions

Only the latest commit on `master` is supported.

## Reporting a vulnerability

Please do not open a public issue for a security problem.

Report it privately through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**. You will get a reply within 7 days.

## What counts

- A way for a project file (`scene.json`, `shots.json`, `assets.json`, map data) to run code it should not.
- Leaks of secrets from `.env`, such as `VAST_API_KEY`, into logs, renders, web pages or rented machines beyond what the render needs.
- Unsafe handling of SSH keys or remote machines in `compute/gpu.sh`.
- Downloads (assets, photos, map data) written outside the project folder.

## Good practice for users

- Keep keys only in your project's `.env`. It is git-ignored.
- Destroy rented machines when a render is done: `bin/pf gpu <project> down`.
- Check the source and licence of any model or texture before you add it.
