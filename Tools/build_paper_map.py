"""Export the approved Paper II plate with Playwright, Chrome and Pillow."""
from base64 import b64decode, b64encode
import json
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright
from porto_paper_plate import porto_plate

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "Assets/Interface/HUD/PaperMap"
SOURCE = TARGET / "Source"
ICONS = ("shop cloth bank monitor gem shield pawn pump depot cross atm exit "
         "square player pin event").split()


def export(page):
    font = b64encode((SOURCE / "BarlowCondensed-Bold.ttf").read_bytes()).decode()
    plate = porto_plate((SOURCE / "Plate.svg").read_text(encoding="utf8"))
    page.set_content(f"""<!doctype html><style>
        @font-face {{font-family:B;src:url(data:font/ttf;base64,{font})}}
        body {{margin:0;background:#e2dcd0}}
        .plate {{display:block;width:2040px;height:1564px}}
    </style>{plate}""")
    grain = page.evaluate((SOURCE / "Grain.js").read_text(encoding="utf8"))
    page.evaluate("""() => {
        const svg = document.querySelector('.plate')
        const streets = svg.querySelector('.streets')
        if (streets.querySelectorAll('text').length !== 10) throw Error('Street count')
        streets.style.display = 'none'
    }""")
    (TARGET / "Grain.png").write_bytes(b64decode(grain.split(',')[1]))
    page.screenshot(path=TARGET / "Chart.png")
    page.evaluate("""async () => {
        const svg = document.querySelector('.plate')
        const streets = svg.querySelector('.streets')
        svg.replaceChildren(streets)
        streets.style.cssText = 'opacity:1;transition:none'
        document.body.style.background = 'transparent'
        await document.fonts.load('14px B')
    }""")
    page.screenshot(path=TARGET / "Streets.png", omit_background=True)
    page.set_viewport_size({"width": 256, "height": 256})
    paths = json.loads((SOURCE / "Icons.json").read_text(encoding="utf8"))
    page.evaluate("""paths => {
        document.body.style.cssText = 'background:transparent;padding:0;display:grid;'
            + 'grid-template-columns:repeat(4,64px);fill:white'
        document.body.innerHTML = paths.map(path =>
            '<svg viewBox="0 0 24 24"><path fill-rule="evenodd" d="'+path+'"/></svg>').join('')
    }""", [paths[name] for name in ICONS])
    page.screenshot(path=TARGET / "Icons.png", omit_background=True)


def verify():
    chart = Image.open(TARGET / "Chart.png")
    streets = Image.open(TARGET / "Streets.png")
    icons = Image.open(TARGET / "Icons.png")
    if chart.size != (4080, 3128) or streets.size != chart.size or not streets.getbbox():
        raise ValueError("Invalid plate or street labels")
    if Image.open(TARGET / "Grain.png").size != (512, 512):
        raise ValueError("Invalid paper grain")
    for size in (16, 24, 32):
        atlas = icons.resize((size * 4, size * 4), Image.Resampling.LANCZOS)
        for index, name in enumerate(ICONS):
            x, y = index % 4 * size, index // 4 * size
            if not atlas.crop((x, y, x + size, y + size)).getbbox():
                raise ValueError(f"Missing {name} at {size}px")


if __name__ == "__main__":
    TARGET.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        try:
            page = browser.new_page(viewport={"width": 2040, "height": 1564}, device_scale_factor=2)
            export(page)
        finally:
            browser.close()
    verify()
