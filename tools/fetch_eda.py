"""Restore the original NASA API response bytes to a separate directory."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    data = json.loads((ROOT/"data/eda/manifest.json").read_text())
    for w in data["windows"]:
        path = args.out/Path(w["raw"]).name
        if path.exists():
            body = path.read_bytes()
        else:
            with urlopen(w["url"], timeout=90) as response:
                body = response.read()
        if hashlib.sha256(body).hexdigest() != w["raw_sha256"]:
            raise ValueError(f"Source bytes differ for {w['mission']}. Original capture is in {w['raw']}.")
        if not path.exists():
            with path.open("xb") as f: f.write(body)
        print(w["mission"], len(body), "bytes verified")


if __name__ == "__main__":
    main()
