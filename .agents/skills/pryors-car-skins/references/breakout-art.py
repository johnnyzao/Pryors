"""Ilustrações da skin: python -B gerar.py [nomes]. Cinco de cada vez; salta as que já existem."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess, sys
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
WALL = "Photorealistic flat, straight-on texture of an old prison cell wall: matte bone-coloured plaster (RGB 226,220,208) with fine grain, faint stains and hairline cracks. Even, soft frontal light, no vignette, no cast shadows of windows, no lamp. Strictly monochrome warm bone, grey and near-black. Raw, criminal, realistic mood, never cartoon. "
END = " No letters, no numbers, no text, no logos, no people, no blood, no watermark. The wall fills the whole image to the edges."
FISSURE = "Photorealistic straight-on photo of a single deep structural fissure in a matte bone-coloured plaster wall (RGB 226,220,208): thick jagged black opening with small chipped, crumbling plaster edges in slightly darker grey-bone tones, natural and irregular, never graphic or outlined in white. Only the fissure and its narrow crumbled edges are shown; the whole rest of the image is one perfectly flat uniform pure green #00FF00, no shadow, no gradient. Very wide 3:1 composition. No text. "
ART = {
 "side-left": WALL + "Very wide panoramic 3:1 composition. The wall is breaking apart: at the far LEFT quarter and the far RIGHT quarter there are large jagged holes with thick broken plaster edges, crumbling chunks and deep black darkness behind, showing a few rusty bent steel reinforcement bars. Long, branching black fissures run from these holes towards the middle. The central half of the image stays almost intact, clean pale plaster with only a few thin cracks." + END,
 "side-right": WALL + "Very wide panoramic 3:1 composition. At the far RIGHT quarter an enormous ragged breach torn through the plaster with deep black darkness behind and thick chipped broken edges, plaster slabs peeling away. At the far LEFT quarter a second, narrower tall fracture splitting the wall from top to bottom. Several long lightning-shaped black fissures connect them, passing along the very top and the very bottom. The central half stays almost intact, clean pale plaster with only hairline cracks." + END,
 "hood": WALL + "Square composition. In the centre a huge smashed hole through the wall, wide jagged outline with thick chipped plaster edges, deep black darkness behind. Inside the hole five vertical heavy steel cell bars, worn grey metal; the two middle bars are violently bent apart outwards, leaving an escape gap. Fissures radiate from the hole to the edges of the image." + END,
 "rear": WALL + "Wide 2:1 composition. A few deep black fissures come in from the left and right edges and break off chunks of plaster in the lower corners, with darkness behind. The upper centre is calm intact plaster." + END,
 "crowbar": "Photorealistic top-down studio photo of one single long heavy forged steel crowbar, wrecking bar with a curved split claw at the top end and a flat chisel at the bottom end. Hexagonal shaft, dark steel body with worn bright bevelled edges, scratches and nicks. The bar is perfectly vertical, very tall narrow composition, whole tool visible with a small margin. The whole background is one perfectly flat uniform pure green #00FF00, no shadow, no gradient, no green reflection on the metal. No text, no logo, no brand.",
 "print": "High-contrast forensic fingerprint made with black powder on pure white, simplified and very coarse so that it reads at tiny size: only about eleven thick, clearly separated black ridges forming a bold whorl, wide pure white gaps between them as thick as the ridges, uneven dusty edges, oval outline. Square composition, print fills the height, pure white background. No text.",
 "crack-a": FISSURE + "One main fracture enters at the far left edge at full width, runs horizontally with a zigzag and tapers to a hairline at the right, with three thinner branches.",
 "crack-b": FISSURE + "One main fracture enters at the far left edge, forks into two long diverging arms after one third, both taper to hairlines at the right; one small plaster chunk is missing at the fork.",
 "pry": "Photorealistic straight-on close-up of crowbar damage on matte bone-coloured painted plaster and metal: four short deep parallel gouges and one crushed dent, paint chipped away showing dark steel, black scratches. The damage is isolated in the centre; the whole rest of the background is one perfectly flat uniform pure green #00FF00, no shadow, no gradient. Square composition. No text.",
}
def one(k):
    out = HERE / f"{k}.png"
    if out.exists():
        return k, "já existe"
    r = subprocess.run([sys.executable, "-B", str(ROOT / "Tools/CodexImage.py"), str(out), ART[k]], capture_output=True, text=True, encoding="utf8", errors="replace")
    return k, (r.stdout + r.stderr).strip()[-300:]
with ThreadPoolExecutor(5) as pool:
    for k in pool.map(one, sys.argv[1:] or ART):
        print(*k, flush=True)
