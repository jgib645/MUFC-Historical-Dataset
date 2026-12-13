"""Stage the research release for Kaggle and write dataset-metadata.json.

    python tools/kaggle/stage_kaggle.py <kaggle-username> [out_dir]   # default out_dir: build/kaggle

Copies every release CSV (flat, one file per table; Kaggle previews CSVs), the gzipped
SQLite file and the release docs into out_dir, and writes dataset-metadata.json from
metadata_template.json with the dataset id <kaggle-username>/mufc-historical-dataset and a
description of every file and column (describe.py), shown in Kaggle's "About this file".
Then, with the Kaggle CLI signed in (~/.kaggle/kaggle.json or KAGGLE_USERNAME/KAGGLE_KEY):

    kaggle datasets create -p build/kaggle            # first time
    kaggle datasets version -p build/kaggle -m "v1.1: ..."   # later updates (new files)
    kaggle datasets metadata <user>/mufc-historical-dataset -p build/kaggle --update
                                                      # title, description, provenance and the
                                                      # file and column descriptions

The dataset is public on Kaggle (a public dataset can't be made private again), so
isPrivate is always false. The metadata update needs the licence as Kaggle names it
("Attribution 4.0 International (CC BY 4.0)"); the short id "CC-BY-4.0" works only for create.
"""
import json, shutil, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from describe import resources  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
REL = ROOT / "release"


def main(user, out):
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    n = 0
    for p in sorted(REL.glob("*/csv/*.csv")):
        shutil.copyfile(p, out / p.name)
        n += 1
    for name in ["mufc_dataset.sqlite.gz", "README.md", "DATASHEET.md", "TABLES.md", "manifest.csv"]:
        shutil.copyfile(REL / name, out / name)
    for name in ["CHANGELOG.md", "CITATION.cff", "LICENSE"]:
        shutil.copyfile(ROOT / name, out / name)
    shutil.copyfile(REL / "notes" / "README_ASSISTS.md", out / "README_ASSISTS.md")
    meta = json.loads((Path(__file__).parent / "metadata_template.json").read_text(encoding="utf-8"))
    meta["id"] = f"{user}/mufc-historical-dataset"
    meta["resources"] = resources()  # Kaggle's "About this file" and column descriptions
    (out / "dataset-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"{n} CSVs + SQLite + docs -> {out}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ROOT / "build" / "kaggle")
