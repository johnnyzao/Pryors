"""Create an inventory or verified gzip copy of a closed run under output/."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = (ROOT / "output").resolve()
BLOCKED_PARTS = {"menu-studio"}


def checked_output_path(value):
    raw = Path(os.path.abspath(os.fspath(ROOT / value)))
    if not raw.is_relative_to(OUTPUT) or raw == OUTPUT:
        raise ValueError("Paths must stay under output/")
    relative = raw.relative_to(OUTPUT)
    if any("preview" in part.lower() or part.lower() in BLOCKED_PARTS for part in relative.parts):
        raise ValueError("Preview paths are excluded")
    current = OUTPUT
    for part in relative.parts:
        current /= part
        if (current.exists() or current.is_symlink()) and is_reparse(current):
            raise ValueError("Reparse points and symlinks are excluded")
    path = raw.resolve()
    if not path.is_relative_to(OUTPUT):
        raise ValueError("Resolved paths must stay under output/")
    if protected_file(path):
        raise ValueError("Preview files are excluded")
    current = raw if raw.is_dir() else raw.parent
    while current != OUTPUT and current.is_relative_to(OUTPUT):
        if current.exists() and has_html_child(current):
            raise ValueError("Paths inside HTML-bearing folders are excluded")
        current = current.parent
    return path


def is_reparse(path):
    info = path.lstat()
    return path.is_symlink() or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def has_html_child(path):
    try:
        return any(item.is_file() and item.suffix.lower() in {".html", ".htm"}
                   for item in path.iterdir())
    except OSError:
        return True


def protected_file(path):
    return path.suffix.lower() in {".html", ".htm"} or "preview" in path.name.lower()


def file_record(path, base):
    if is_reparse(path) or protected_file(path):
        return None
    try:
        info = path.stat(follow_symlinks=False)
    except OSError:
        return None
    if not path.is_file() or info.st_nlink > 1:
        return None
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return {"path": path.relative_to(base).as_posix(), "bytes": info.st_size,
            "modified_ns": info.st_mtime_ns, "sha256": digest.hexdigest()}


def manifest(source_value, destination_value):
    source = checked_output_path(source_value)
    destination = checked_output_path(destination_value)
    if not source.is_dir() or source.is_symlink():
        raise ValueError("Run source must be an existing, ordinary output/ directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise FileExistsError(destination)
    files = []
    for current, dirs, names in os.walk(source, followlinks=False):
        current_path = Path(current)
        dirs[:] = [name for name in dirs if not is_reparse(current_path / name)
                   and "preview" not in name.lower() and name.lower() not in BLOCKED_PARTS
                   and not has_html_child(current_path / name)]
        for name in names:
            row = file_record(current_path / name, source)
            if row:
                files.append(row)
    payload = {"format": 1, "source": source.relative_to(OUTPUT).as_posix(),
               "files": sorted(files, key=lambda row: row["path"])}
    with destination.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(payload, stream, indent=2)
        stream.write("\n")
    return payload


def compress_copy(source_value, destination_value):
    source = checked_output_path(source_value)
    destination = checked_output_path(destination_value)
    if not source.is_file() or source.is_symlink() or protected_file(source):
        raise ValueError("Compression source must be an ordinary non-preview file under output/")
    if source.stat().st_nlink > 1:
        raise ValueError("Hard-linked inputs are excluded")
    if has_html_child(source.parent) or has_html_child(destination.parent):
        raise ValueError("HTML-bearing folders are excluded")
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    before = hashlib.sha256()
    original_bytes = 0
    with source.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            before.update(chunk)
            original_bytes += len(chunk)
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".run-archive-", delete=False) as temp:
            temp_name = temp.name
        with source.open("rb") as incoming, open(temp_name, "wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as zipped:
                for chunk in iter(lambda: incoming.read(1024 * 1024), b""):
                    zipped.write(chunk)
        after = hashlib.sha256()
        with gzip.open(temp_name, "rb") as restored:
            for chunk in iter(lambda: restored.read(1024 * 1024), b""):
                after.update(chunk)
        if after.digest() != before.digest():
            raise OSError("Compressed copy failed SHA-256 round-trip verification")
        # A hard link is an atomic create-if-absent operation on the same volume.
        os.link(temp_name, destination)
    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)
    compressed_bytes = destination.stat().st_size
    return {"source": str(source.relative_to(ROOT)), "archive": str(destination.relative_to(ROOT)),
            "original_bytes": original_bytes, "compressed_bytes": compressed_bytes,
            "saved_bytes_if_source_were_retired": original_bytes - compressed_bytes,
            "sha256": before.hexdigest(), "verified": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    inventory = sub.add_parser("manifest", help="write a hash inventory without changing the run")
    inventory.add_argument("source", help="run folder relative to the project root, under output/")
    inventory.add_argument("destination", help="new manifest path relative to the project root, under output/")
    compress = sub.add_parser("compress", help="create a verified additive .gz copy of one closed-run file")
    compress.add_argument("source", help="file relative to the project root, under output/")
    compress.add_argument("destination", help="new archive path relative to the project root, under output/")
    args = parser.parse_args()
    result = (manifest(args.source, args.destination) if args.action == "manifest"
              else compress_copy(args.source, args.destination))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
