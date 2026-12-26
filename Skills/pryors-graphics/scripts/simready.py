"""Search, inspect and download NVIDIA SimReady Assets on demand from Hugging Face.

Uses only the Python standard library. Caches the dataset directory index and
downloads into output/simready/ so the 506 GB dataset is never cloned wholesale.
"""

from argparse import ArgumentParser
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from unicodedata import normalize
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

DATASET_ID = "nvidia/simready-assets"
API_BASE = f"https://huggingface.co/api/datasets/{DATASET_ID}"
RESOLVE_BASE = f"https://huggingface.co/datasets/{DATASET_ID}/resolve/main"
DATASET_URL = f"https://huggingface.co/datasets/{DATASET_ID}"
USER_AGENT = "PRYORS-SimReady/1.0"
NEXT_LINK_RE = re.compile(r'<([^>]+)>;\s*rel="next"')


def project_root() -> Path:
    for folder in (*Path(__file__).resolve().parents, Path.cwd()):
        if (folder / "Pryors.uproject").is_file():
            return folder
    raise SystemExit("Run this script from inside the Pryors repository.")


def cache_dir() -> Path:
    return project_root() / "output" / "simready"


def fold(value: str) -> str:
    return "".join(c for c in normalize("NFD", str(value).casefold()) if c.isalnum())


def http_get(url: str, timeout: int = 30) -> tuple[bytes, dict[str, str]]:
    req = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(req, timeout=timeout) as response:
            headers = {k.lower(): v for k, v in response.headers.items()}
            return response.read(), headers
    except HTTPError as exc:
        raise SystemExit(f"HTTP {exc.code} fetching {url}") from exc
    except URLError as exc:
        raise SystemExit(f"Network error fetching {url}: {exc.reason}") from exc


def http_json(url: str, timeout: int = 30):
    raw, headers = http_get(url, timeout=timeout)
    return json.loads(raw.decode("utf-8")), headers


def load_index(refresh: bool = False) -> list[str]:
    index_path = cache_dir() / "index.json"
    if index_path.is_file() and not refresh:
        data = json.loads(index_path.read_text(encoding="utf-8"))
        assets = data.get("assets")
        if isinstance(assets, list) and assets:
            return assets

    url = f"{API_BASE}/tree/main?limit=1000"
    assets: list[str] = []
    while url:
        items, headers = http_json(url)
        for item in items:
            if item.get("type") == "directory" and item.get("path"):
                assets.append(item["path"])
        link = headers.get("link", "")
        match = NEXT_LINK_RE.search(link)
        url = match.group(1) if match else ""

    assets = sorted(set(assets))
    index_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "dataset": DATASET_ID,
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "count": len(assets),
        "assets": assets,
    }
    index_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return assets


def list_asset_files(asset_id: str) -> list[dict]:
    encoded = quote(asset_id, safe="")
    url = f"{API_BASE}/tree/main/{encoded}?recursive=true&limit=1000"
    files: list[dict] = []
    while url:
        items, headers = http_json(url)
        for item in items:
            if item.get("type") == "file" and item.get("path"):
                files.append(item)
        link = headers.get("link", "")
        match = NEXT_LINK_RE.search(link)
        url = match.group(1) if match else ""
    return files


def fetch_optional_json(asset_id: str, rel_path: str) -> dict:
    url = f"{RESOLVE_BASE}/{quote(asset_id, safe='')}/{quote(rel_path, safe='/')}"
    try:
        data, _ = http_json(url)
        return data if isinstance(data, dict) else {}
    except SystemExit:
        return {}


def select_files(files: list[dict], mode: str) -> list[dict]:
    if mode == "full":
        return files
    if mode == "thumb":
        selected = []
        for f in files:
            p = f["path"]
            if (
                "/.thumbs/" in p
                or p.endswith("/com.nvidia.simready.packaging.json")
                or p.endswith("/.metadata/LICENSE.txt")
                or p.endswith("/.metadata/com.nvidia.simready.root_usds.json")
            ):
                selected.append(f)
        return selected

    selected = []
    for f in files:
        p = f["path"]
        if "/source_assets/" in p or "/runnables/" in p:
            continue
        if mode == "geometry" and "/Textures/" in p:
            continue
        selected.append(f)
    return selected


def fmt_size(num_bytes: int) -> str:
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.2f} MB"
    if num_bytes >= 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes} B"


def cmd_search(args) -> int:
    terms = [fold(t) for t in args.terms]
    if not all(terms):
        raise SystemExit("Give one or more search words.")
    assets = load_index(refresh=args.refresh)

    exact_all = []
    any_match = []
    for asset_id in assets:
        folded = fold(asset_id)
        if all(t in folded for t in terms):
            exact_all.append(asset_id)
        elif any(t in folded for t in terms):
            any_match.append(asset_id)

    results = exact_all if exact_all else any_match
    mode_label = "all terms" if exact_all else "any term"
    print(f"SimReady index: {len(assets)} assets | Matches ({mode_label}): {len(results)}")
    for asset_id in results[: args.limit]:
        print(asset_id)
    if len(results) > args.limit:
        print(f"... ({len(results) - args.limit} more; pass --limit to see more)")
    return 0


def cmd_info(args) -> int:
    asset_id = args.asset_id.strip("/")
    files = list_asset_files(asset_id)
    if not files:
        raise SystemExit(f"Asset not found or empty: {asset_id}")

    packaging = fetch_optional_json(asset_id, "com.nvidia.simready.packaging.json")
    root_usds = fetch_optional_json(asset_id, ".metadata/com.nvidia.simready.root_usds.json")

    thumb_files = [f for f in files if "/.thumbs/" in f["path"]]
    size_thumb = sum(f.get("size", 0) for f in select_files(files, "thumb"))
    size_geom = sum(f.get("size", 0) for f in select_files(files, "geometry"))
    size_tex = sum(f.get("size", 0) for f in select_files(files, "textures"))
    size_full = sum(f.get("size", 0) for f in files)

    print(f"Asset:      {asset_id}")
    print(f"URL:        {DATASET_URL}/tree/main/{asset_id}")
    print(f"Package ID: {packaging.get('package_id', 'unknown')}")
    print(f"License:    {packaging.get('license', 'check .metadata/LICENSE.txt')}")
    print(f"Root USDs:  {', '.join(root_usds.get('entries', [])) or 'unknown'}")
    print(f"Thumbnails: {', '.join(f['path'] for f in thumb_files) or 'none'}")
    print(f"Files:      {len(files)} total")
    print(f"Download sizes:")
    print(f"  thumb    : {fmt_size(size_thumb)}")
    print(f"  geometry : {fmt_size(size_geom)} (default; USD + payloads + thumbs + license)")
    print(f"  textures : {fmt_size(size_tex)} (geometry + Textures/)")
    print(f"  full     : {fmt_size(size_full)} (includes duplicated source_assets/ and runnables/)")
    return 0


def download_file(remote_path: str, dest: Path, expected_size: int | None) -> bool:
    if dest.is_file() and expected_size is not None and dest.stat().st_size == expected_size:
        return False
    url = f"{RESOLVE_BASE}/{quote(remote_path, safe='/')}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(req, timeout=60) as response, dest.open("wb") as out:
            while True:
                chunk = response.read(1024 * 256)
                if not chunk:
                    break
                out.write(chunk)
    except HTTPError as exc:
        raise SystemExit(f"HTTP {exc.code} downloading {remote_path}") from exc
    except URLError as exc:
        raise SystemExit(f"Network error downloading {remote_path}: {exc.reason}") from exc
    return True


def write_provenance(dest_root: Path, asset_id: str, mode: str, packaging: dict, root_usds: dict) -> None:
    license_id = packaging.get("license", "CC-BY-4.0 (verify .metadata/LICENSE.txt)")
    package_id = packaging.get("package_id", "unknown")
    entries = root_usds.get("entries", [])
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines = [
        f"# SimReady Provenance — {asset_id}",
        "",
        f"- **Source:** {DATASET_URL}/tree/main/{asset_id}",
        f"- **Dataset:** `{DATASET_ID}` (NVIDIA SimReady Assets)",
        f"- **Package ID:** `{package_id}`",
        f"- **License:** `{license_id}` (verify `.metadata/LICENSE.txt` before derivative use)",
        f"- **Downloaded:** {today} (mode: `{mode}`)",
        f"- **Root USD(s):** {', '.join(f'`{e}`' for e in entries) if entries else 'check `simready_usd/`'}",
        "",
        "## PRYORS usage note",
        "",
        "- Use as visual/proportion reference, retopology base, or high-poly bake source in Blender.",
        "- Do not import raw SimReady USD meshes or MDL materials directly into Unreal.",
        "- If geometry or textures are derived from this asset, keep CC BY 4.0 attribution to NVIDIA,",
        "  a link to the license, and a summary of changes in the asset family README and game credits.",
        "",
    ]
    (dest_root / "PROVENANCE.md").write_text("\n".join(lines), encoding="utf-8")


def cmd_fetch(args) -> int:
    asset_id = args.asset_id.strip("/")
    files = list_asset_files(asset_id)
    if not files:
        raise SystemExit(f"Asset not found or empty: {asset_id}")

    selected = select_files(files, args.mode)
    dest_root = Path(args.out).resolve() if args.out else (cache_dir() / asset_id)
    dest_root.mkdir(parents=True, exist_ok=True)

    packaging = fetch_optional_json(asset_id, "com.nvidia.simready.packaging.json")
    root_usds = fetch_optional_json(asset_id, ".metadata/com.nvidia.simready.root_usds.json")

    downloaded = 0
    skipped = 0
    total_bytes = 0
    prefix = f"{asset_id}/"
    for item in selected:
        remote_path = item["path"]
        rel = remote_path[len(prefix) :] if remote_path.startswith(prefix) else remote_path
        target = dest_root / rel
        size = item.get("size")
        if download_file(remote_path, target, size):
            downloaded += 1
            total_bytes += size or 0
        else:
            skipped += 1

    write_provenance(dest_root, asset_id, args.mode, packaging, root_usds)
    print(f"Saved to:   {dest_root}")
    print(f"Mode:       {args.mode}")
    print(f"License:    {packaging.get('license', 'check .metadata/LICENSE.txt')}")
    print(f"Files:      {downloaded} downloaded ({fmt_size(total_bytes)}), {skipped} cached")
    if root_usds.get("entries"):
        for entry in root_usds["entries"]:
            print(f"Root USD:   {dest_root / entry}")
    thumbs = [f["path"] for f in selected if "/.thumbs/" in f["path"]]
    for t in thumbs:
        rel = t[len(prefix) :] if t.startswith(prefix) else t
        print(f"Thumbnail:  {dest_root / rel}")
    return 0


def main() -> int:
    parser = ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="Search the SimReady asset index by keywords.")
    p_search.add_argument("terms", nargs="+", help="Keywords to match against asset names.")
    p_search.add_argument("--limit", type=int, default=25, help="Maximum results to print.")
    p_search.add_argument("--refresh", action="store_true", help="Refresh the cached Hugging Face index.")
    p_search.set_defaults(func=cmd_search)

    p_info = sub.add_parser("info", help="Inspect license, root USD, thumbnail and download sizes.")
    p_info.add_argument("asset_id", help="Exact asset folder name from search.")
    p_info.set_defaults(func=cmd_info)

    p_fetch = sub.add_parser("fetch", help="Download a single asset on demand into output/simready/.")
    p_fetch.add_argument("asset_id", help="Exact asset folder name from search.")
    p_fetch.add_argument(
        "--mode",
        choices=("thumb", "geometry", "textures", "full"),
        default="geometry",
        help="Download scope (default: geometry, skipping heavy Textures/ and duplicated source_assets/).",
    )
    p_fetch.add_argument("--out", help="Custom destination directory (defaults to output/simready/<asset_id>).")
    p_fetch.set_defaults(func=cmd_fetch)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
