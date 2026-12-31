"""Organize DreamVault drops by intent, preserving names and bundle structure."""

import argparse
from fnmatch import fnmatchcase
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parent
HOME = Path(os.environ.get("DREAMVAULT_HOME") or ROOT)
HOLDING = HOME / "holding"
VAULT = HOME / "vault"
COLLECTIONS = ("library", "projects")
CARD = "asset.md"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
LICENSE = ROOT / "licenses" / "DreamVault-Asset-License-1.0.md"


def directory(path):
    """Check each component below HOME before descending, including dangling links."""
    current = HOME
    for part in path.relative_to(HOME).parts:
        current /= part
        if current.is_symlink() or (current.exists() and not current.is_dir()):
            raise ValueError(f"Expected a real directory at {current}")
    return path


def initialize():
    for folder in [HOLDING, *(VAULT / name for name in COLLECTIONS)]:
        directory(folder).mkdir(parents=True, exist_ok=True)
        print(folder)


def entries(folder):
    with os.scandir(folder) as scan:
        return sorted((Path(item.path) for item in scan), key=lambda p: p.name)


def catalog(query):
    for collection in COLLECTIONS:
        for kind in entries(directory(VAULT / collection)):
            if kind.is_symlink() or not kind.is_dir():
                continue
            for item in entries(kind):
                if item.is_symlink() or not item.is_dir():
                    continue
                card = item / CARD
                label = item.relative_to(VAULT).as_posix()
                if card.is_symlink() or not card.is_file():
                    print(f"Missing or invalid card at {card}", file=sys.stderr)
                    continue
                if query.casefold() in (label + "\n" + card.read_text(encoding="utf-8")).casefold():
                    print(label)


def destination(value):
    parts = value.split("/")
    if (len(parts) < 4 or parts[0] not in COLLECTIONS
            or any(not SLUG.fullmatch(p) for p in parts)):
        raise ValueError(f"Use library|projects/kind/name/role with lowercase slugs: {value}")
    return directory(VAULT.joinpath(*parts))


def check_bundle(path):
    if path.is_symlink():
        raise ValueError(f"Cannot import a symbolic link: {path}")
    if path.is_dir():
        for child in entries(path):
            check_bundle(child)
    elif not path.is_file():
        raise ValueError(f"Expected a regular file or folder: {path}")


def plan(batch, routes):
    if batch and ("\\" in batch or ":" in batch or
                  any(part in ("", ".", "..") for part in batch.split("/"))):
        raise ValueError("Choose a relative subfolder of holding")
    sources = entries(directory(HOLDING / batch))
    by_name = {path.name: path for path in sources}
    moves = {}
    cards = set()
    for route in routes:
        target = destination(route[0])
        card = VAULT.joinpath(*target.relative_to(VAULT).parts[:3]) / CARD
        if card.is_symlink() or (card.exists() and not card.is_file()):
            raise ValueError(f"Invalid card: {card}")
        if len(route) == 1:
            raise ValueError(f"Missing file pattern for {route[0]}")
        for pattern in route[1:]:
            if pattern in by_name:
                matches = [by_name[pattern]]
            else:
                matches = [p for p in sources if fnmatchcase(p.name, pattern)
                           and (not p.name.startswith(".") or pattern.startswith("."))]
            if not matches:
                raise ValueError(f"No matches for {pattern!r}")
            for source in matches:
                if source in moves:
                    raise ValueError(f"Overlapping selection: {source}")
                dest = target / source.name
                if dest.exists() or dest.is_symlink():
                    raise ValueError(f"Already exists: {dest}")
                moves[source] = dest
                cards.add(card)
    # A bundle named "textures" must not swallow a second route into textures/.
    targets = set(moves.values())
    for source, dest in moves.items():
        if any(parent in targets for parent in dest.parents):
            raise ValueError(f"Destination inside another import: {dest}")
        check_bundle(source)
    return moves, cards, [p for p in sources if p not in moves]


def create_card(card):
    if card.exists():
        return
    card.parent.mkdir(parents=True, exist_ok=True)
    with card.open("x", encoding="utf-8") as out:
        out.write(f"""# {card.parent.name}

- Purpose and tags
- Source and creator
- Allowed uses, attribution and evidence (unknown)
- Tools, versions and entry points
- Related items and dependencies
""")


def move(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(dest)
        source.rename(dest)
    else:
        # Create the new name exclusively before releasing the old one.
        os.link(source, dest)
        source.unlink()


def organize(args):
    moves, cards, held = plan(args.batch, args.to)
    for source, dest in moves.items():
        print(f"{str(source.relative_to(HOME))!r} -> {str(dest.relative_to(HOME))!r}")
    for source in held:
        print(f"Held: {source.name!r}")
    if args.command == "apply":
        for card in sorted(cards):
            create_card(card)
        for source, dest in moves.items():
            move(source, dest)
    print(f"{'Moved' if args.command == 'apply' else 'Planned'} {len(moves)}, held {len(held)}")


def package(args):
    """Bundle only explicitly selected, fully cleared MachineDreamsTV files."""
    if not SLUG.fullmatch(args.name):
        raise ValueError("Use a lowercase release name such as lantern-v1")
    published = ROOT / "published"
    output = published / f"{args.name}.zip"
    if published.is_symlink() or output.is_symlink() or output.exists():
        raise ValueError(f"Refusing linked directory or existing release: {output}")

    license_bytes = LICENSE.read_bytes()
    # The license owns the copyable credit line.
    credits = re.findall(r"^> (Models by MachineDreamsTV — DreamVault — https://\S+)\r?$",
                         license_bytes.decode("utf-8"), re.MULTILINE)
    if len(credits) != 1:
        raise ValueError(f"Missing or ambiguous credit in {LICENSE}")
    notice = (
        f"{credits[0]}\n\n"
        "MachineDreamsTV releases the following files under the enclosed "
        "DreamVault Asset License 1.0.\n\n"
        + "".join(f"- {name}\n" for name in args.files)
    ).encode("utf-8")
    metadata = {LICENSE.name: license_bytes, "NOTICE.txt": notice}
    reserved = {name.casefold() for name in metadata}
    selected = {}
    for name in args.files:
        parts = name.split("/")
        if (any(not p or p.startswith(".") or p.endswith((" ", ".")) for p in parts)
                or "\\" in name or ":" in name or not name.isprintable()
                or parts[0].casefold() in reserved or name.casefold() in selected):
            raise ValueError(f"Unsafe, reserved or duplicate release path: {name!r}")
        path = args.source
        for part in parts:
            if path.is_symlink():
                raise ValueError(f"Linked source directory: {path}")
            path /= part
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected a regular release file: {path}")
        with path.open("rb") as stream:
            if stream.read(64).startswith(b"version https://git-lfs.github.com/spec/v1"):
                raise ValueError(f"Fetch the Git LFS content first: {path}")
        selected[name.casefold()] = path

    published.mkdir(exist_ok=True)
    # Expose the final name only after verifying the complete archive.
    with TemporaryDirectory(dir=published) as tmp:
        archive = Path(tmp) / "release.tmp"
        with ZipFile(archive, "x", strict_timestamps=False) as bundle:
            for name in args.files:
                bundle.write(selected[name.casefold()], name)
            for name, data in metadata.items():
                bundle.writestr(name, data)
        with ZipFile(archive) as bundle:
            if (bundle.namelist() != [*args.files, *metadata] or bundle.testzip()
                    or any(bundle.read(n) != data for n, data in metadata.items())):
                raise ValueError("Release verification failed")
        os.link(archive, output)
    sys.stdout.buffer.write(f"Verified {output}\n".encode("utf-8", "backslashreplace") + notice)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="create local folders")
    find = commands.add_parser("find", help="search paths and asset cards")
    find.add_argument("query", nargs="?", default="")
    release = commands.add_parser("package", help="build a local licensed model ZIP")
    release.add_argument("name", help="release name without .zip")
    release.add_argument("source", type=Path, help="reviewed source directory")
    release.add_argument("files", nargs="+", help="covered files relative to source")
    for name, help_text in [("sort", "preview routes"), ("apply", "move selected entries")]:
        command = commands.add_parser(name, help=help_text, allow_abbrev=False)
        command.add_argument("--from", dest="batch", default="", help="relative holding subfolder")
        command.add_argument("--to", nargs="+", action="append", default=[],
                             help="collection/kind/name/role and quoted globs, repeatable")
    args = parser.parse_args()
    try:
        if not HOME.is_absolute() or ROOT in HOME.resolve().parents:
            raise ValueError("Use an absolute DREAMVAULT_HOME outside the checkout or unset it")
        print(f"Storage: {HOME}", file=sys.stderr)
        if args.command == "init":
            initialize()
        elif args.command == "find":
            catalog(args.query)
        elif args.command == "package":
            package(args)
        else:
            organize(args)
    except (ValueError, OSError, BadZipFile) as error:
        parser.exit(1, f"DreamVault: {error}\n")


if __name__ == "__main__":
    main()
