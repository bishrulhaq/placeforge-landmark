"""Link this checkout into an existing workspace without overwriting other skills."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def link(workspace, claude=False):
    workspace = Path(workspace).expanduser().resolve(strict=True)
    folder = workspace / (".claude" if claude else ".agents") / "skills"
    target = folder / "placeforge-landmark"
    if target == ROOT or (target.is_symlink() and target.resolve() == ROOT):
        return target
    if target.is_symlink() or target.exists():
        raise FileExistsError(f"Existing skill left untouched at {target}")
    folder.mkdir(parents=True, exist_ok=True)
    target.symlink_to(ROOT, target_is_directory=True)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", help="Existing project directory, or ~ for a personal installation")
    parser.add_argument("--claude", action="store_true", help="Use .claude instead of the shared Codex and Gemini CLI path")
    args = parser.parse_args()
    try:
        print(link(args.workspace, args.claude))
    except (OSError, RuntimeError) as error:
        parser.error(str(error))
