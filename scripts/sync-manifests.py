#!/usr/bin/env python3
"""Copy config/ and looks/ files into the Miabi manifests that embed them.

  scripts/sync-manifests.py           update the manifests
  scripts/sync-manifests.py --check   change nothing, exit 1 if any is out of date

Edit the source files, never the embedded copies. Needs only Python 3.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOOK = "petals"  # the look miabi.yaml ships with

# A Config's data section: the "  data:" line and everything indented below it.
DATA = re.compile(r"^  data:\n(?:(?: {4}.*)?\n)+", re.M)


def fail(message):
    sys.exit(f"error: {message}")


def embed(manifest, config, source):
    """Return the manifest text with `config`'s data rebuilt from the `source` files."""
    docs = re.split(r"^(---\n)", manifest, flags=re.M)
    hits = [i for i, d in enumerate(docs)
            if re.search(r"^kind: Config$", d, re.M) and re.search(rf"^  name: {config}$", d, re.M)]
    if len(hits) != 1:
        fail(f"expected one Config/{config}, found {len(hits)}")
    doc = docs[hits[0]]
    section = DATA.search(doc)
    if not section:
        fail(f"Config/{config} has no data section")

    # Keep the manifest's file order; files it doesn't list yet go last.
    files = {p.name: p for p in sorted(source.iterdir())
             if p.is_file() and p.name != "miabi.yaml" and not p.name.startswith(".")}
    order = [k for k in re.findall(r"^    ([\w.-]+): \|$", section[0], re.M) if k in files]
    order += [k for k in files if k not in order]

    data = "  data:\n"
    for name in order:
        text = files[name].read_text(encoding="utf-8")
        if not text.strip() or text[0] in " \n" or not text.endswith("\n") or text.endswith("\n\n"):
            fail(f"{files[name].relative_to(ROOT)} must start with text and end with exactly one newline")
        body = "".join("      " + l if l.strip("\n") else l for l in text.splitlines(keepends=True))
        data += f"    {name}: |\n{body}"
    docs[hits[0]] = doc[:section.start()] + data + doc[section.end():]
    return "".join(docs)


def main():
    if sys.argv[1:] not in ([], ["--check"]):
        fail("usage: sync-manifests.py [--check]")
    check = bool(sys.argv[1:])

    looks = sorted(p for p in (ROOT / "looks").iterdir() if p.is_dir())
    targets = [(ROOT / "miabi.yaml", [("homepage-config", ROOT / "config"),
                                      ("homepage-look", ROOT / "looks" / DEFAULT_LOOK)])]
    targets += [(look / "miabi.yaml", [("homepage-look", look)]) for look in looks]

    stale = []
    for path, configs in targets:
        name = path.relative_to(ROOT)
        if not path.is_file():
            fail(f"{name} is missing; copy one from another look")
        old = new = path.read_text(encoding="utf-8")
        for config, source in configs:
            new = embed(new, config, source)
        if new != old:
            stale.append(name)
            if not check:
                path.write_text(new, encoding="utf-8")

    for name in stale:
        print(f"{'out of date' if check else 'updated'}: {name}")
    if check and stale:
        sys.exit("Run scripts/sync-manifests.py and commit the result.")
    if not stale:
        print(f"{len(targets)} manifests up to date")


if __name__ == "__main__":
    main()
