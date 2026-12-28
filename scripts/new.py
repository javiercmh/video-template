# /// script
# requires-python = ">=3.11"
# ///
"""Creates the folder for a new video: uv run scripts/new.py my-video"""
import re, shutil, sys
from pathlib import Path

if len(sys.argv) != 2 or not re.fullmatch(r"[\w.-]+", sys.argv[1]): sys.exit("Usage: uv run scripts/new.py my-video   (letters, numbers, - and _)")
root = Path(__file__).resolve().parent.parent; dst = root / "videos" / sys.argv[1]
if dst.exists(): sys.exit(f"{dst} already exists")
shutil.copytree(root / "template", dst, ignore=shutil.ignore_patterns(".gitkeep"))
print(f"Created {dst}\nNext: put your recordings in {dst / 'recordings'} and list them in video.toml")
