"""Build a content-addressed static site and optionally stage Vercel Build Output."""
import argparse
from io import BytesIO
from importlib.metadata import version
from pathlib import Path
from platform import machine, python_version
from shutil import copytree, rmtree
from subprocess import DEVNULL, CalledProcessError, check_output
from tempfile import TemporaryDirectory

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image
from threadpoolctl import threadpool_limits

from .static_evidence import build_evidence
from .static_export import ROOT, digest, fit_baseline, json_bytes, model_artifact, provenance

UI = ROOT / "source/ui"
WEB = ROOT / "web"
FONTS = (("PalmerTitle", "normal", "playfair.woff2"),
         ("PalmerTitle", "italic", "playfair-italic.woff2"),
         ("PalmerSans", "normal", "source.woff2"))
PHOTOS = ("adelie", "chinstrap", "gentoo")


def web_font(path):
    # Latin, Latin Extended and combining marks retain the Vietnamese repertoire.
    codepoints = set()
    for lo, hi in [(0x20, 0x24f), (0x300, 0x36f), (0x1e00, 0x1eff), (0x2000, 0x22ff)]:
        codepoints.update(range(lo, hi + 1))
    font = TTFont(path, recalcTimestamp=False)
    # The OFL sources reserve their family names. Give the web subsets new names.
    replacements = (("Source Sans 3", "Palmer Text"), ("SourceSans3", "PalmerText"),
                    ("Playfair Display", "Palmer Display"), ("PlayfairDisplay", "PalmerDisplay"))
    for name in font["name"].names:
        if name.nameID in (0, 7, 8, 9, 10, 11, 12, 13, 14):
            continue
        text = name.toUnicode()
        for old, new in replacements:
            text = text.replace(old, new)
        name.string = text.encode(name.getEncoding())
    subsetter = subset.Subsetter()
    subsetter.populate(unicodes=codepoints)
    subsetter.subset(font)
    buffer = BytesIO()
    font.save(buffer)
    return buffer.getvalue()


def web_photo(path):
    with Image.open(path) as image:
        image.thumbnail((1920, 1920), Image.Resampling.LANCZOS)
        buffer = BytesIO()
        image.save(buffer, "WEBP", quality=88, method=6, icc_profile=image.info.get("icc_profile"))
        return buffer.getvalue()


def ui_assets():
    assets = {}
    for name in ("inference", "ui", "result", "figures", "plot", "format"):
        assets[name + ".mjs"] = (WEB / (name + ".mjs")).read_bytes()
    for name in ("anatomy", "measurement", "figure-picker", "chart"):
        assets[name + ".mjs"] = (UI / (name + ".js")).read_bytes()
    for name in ("anatomy.svg", "glossary.html"):
        assets[name] = (UI / name).read_bytes()
    assets["plates.json"] = (UI / "wildlife/collection.json").read_bytes()
    for name in PHOTOS:
        assets[name + ".webp"] = web_photo(UI / "wildlife" / (name + ".webp"))
        assets[name + "-detail.webp"] = (UI / "wildlife" / (name + "-detail.webp")).read_bytes()
    fonts = []
    for family, style, filename in FONTS:
        assets[filename] = web_font(UI / "fonts" / filename)
        fonts.append(f"@font-face{{font-family:{family};font-style:{style};"
                     f"src:url(./{filename}) format('woff2');font-weight:200 900;font-display:swap}}")
    assets["font-licenses.txt"] = b"\n\n".join((UI / "fonts" / filename).read_bytes()
                                             for filename in ("playfair-OFL.txt", "source-OFL.txt"))
    assets["style.css"] = "\n".join([*fonts, *(path.read_text(encoding="utf-8") for path in
                                                [UI / "panel.css", UI / "wildlife.css", WEB / "static.css"])]).encode()
    return assets


def build(output, source_sha, *, dirty=False):
    with threadpool_limits(limits=1):
        baseline = fit_baseline()
        model = json_bytes(model_artifact(baseline))
        evidence = json_bytes(build_evidence(baseline))
    manifest = provenance(baseline, source_sha)
    assets = {**ui_assets(), "models.json": model, "evidence.json": evidence}
    files = {name: {"sha256": digest(content), "bytes": len(content)} for name, content in sorted(assets.items())}
    manifest.update(site="palmer-lab01-static", artifactSHA256=digest(model),
                    evidenceSHA256=digest(evidence), files=files, sourceDirty=dirty,
                    buildEnvironment={"python": python_version(), "architecture": machine(),
                                      **{name: version(name) for name in ("matplotlib", "pillow", "fonttools", "brotli")}})
    document = (WEB / "index.html").read_bytes()
    release = digest(json_bytes(manifest) + document)[:24]
    manifest.update(release=release, path=f"assets/{release}/")
    manifest_bytes = json_bytes(manifest)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="palmer-site-", dir=output.parent) as temp:
        root = Path(temp) / "site"
        directory = root / manifest["path"]
        directory.mkdir(parents=True)
        for name, content in assets.items():
            (directory / name).write_bytes(content)
        (directory / "manifest.json").write_bytes(manifest_bytes)
        (root / "manifest.json").write_bytes(manifest_bytes)
        (root / "index.html").write_bytes(document.replace(b"__RELEASE__", release.encode()))
        (root / ".nojekyll").touch()
        if output.exists():
            previous = output / "manifest.json"
            if not previous.is_file() or b'"site":"palmer-lab01-static"' not in previous.read_bytes():
                raise ValueError(f"Build output directory is occupied: {output}")
            rmtree(output)
        root.rename(output)
    return manifest


def stage_vercel(site, output):
    static = output / "static"
    if output.exists():
        if (output / "config.json").is_file() and static.is_dir() and not (output / "functions").exists():
            rmtree(output)
        else:
            raise ValueError(f"Vercel output directory is occupied: {output}")
    copytree(site, static)
    routes = [
        {"src": "^/assets/.*$", "headers": {"Cache-Control": "public, max-age=31536000, immutable"}, "continue": True},
        {"src": "^/(?:|index.html|manifest.json)$", "headers": {"Cache-Control": "public, max-age=0, must-revalidate"},
         "continue": True},
        {"handle": "filesystem"},
    ]
    (output / "config.json").write_bytes(json_bytes({"version": 3, "routes": routes}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--vercel", action="store_true", help="Stage output for vercel deploy --prebuilt")
    args = parser.parse_args()
    try:
        top = check_output(["git", "rev-parse", "--show-toplevel"], cwd=ROOT, text=True, stderr=DEVNULL).strip()
        if Path(top).resolve() != ROOT:
            raise ValueError("The project is not the root of this Git checkout.")
        source_sha = check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        dirty = bool(check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip())
    except (OSError, CalledProcessError, ValueError):
        if args.vercel:
            parser.error("Vercel builds require a clean Git checkout.")
        source_sha, dirty = "unknown", True
    if args.vercel and dirty:
        parser.error("Commit source changes before building a deployable Vercel artifact.")
    manifest = build(args.output.resolve(), source_sha, dirty=dirty)
    if args.vercel:
        stage_vercel(args.output.resolve(), ROOT / ".vercel/output")
    print(f"Lab01 {manifest['sourceSHA']} · {manifest['release']} · {manifest['artifactSHA256']}")


if __name__ == "__main__":
    main()
