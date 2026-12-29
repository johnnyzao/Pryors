"""Verify the stored shore atlas and compile the complete custom expression on Windows."""
import ast
from pathlib import Path
import subprocess
import sys
import tempfile

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
from water_field import RIVER, crossings, has_beach, marina, pixels, porto


def verify_atlas():
    atlas = cv2.imread(str(RIVER / "T_Shore.png"))
    assert atlas.shape == (4096, 4096, 3)
    assert np.array_equal(atlas[:, :, 2], porto())
    assert np.array_equal(atlas[:, :, 1], marina())
    if has_beach():
        assert np.array_equal(atlas[:, :, 0], porto(True))
    assert np.count_nonzero(atlas[:, :, 0]) > 10000

    def sample(x, y, channel):
        u, v = pixels([x, y])
        return int(atlas[v, u, channel])

    assert sample(0, 0, 2) == 0
    assert sample(11.1, 119, 2) >= 225
    assert sample(11.1, 116, 2) in range(90, 180)
    assert sample(11.1, 110, 2) == 0
    # The current follows both quays. Each transect must find two foam bands.
    for x in range(-480, 521, 40):
        ys = np.where(atlas[:, pixels([x,0])[0], 2] >= 220)[0] / 2 - 1024
        assert np.any((-200 < ys) & (ys < -100)), x
        assert np.any((100 < ys) & (ys < 200)), x
    assert sample(0, 0, 1) == 0
    edges = crossings(np.array([[[0,0,-1],[2,0,1],[0,2,1]], [[0,0,1],[2,0,1],[0,2,1]]]), 0.)
    assert np.allclose(edges, [[[1,0],[0,1]]])
    print("PASS shore atlas, bridge piers, river transects and sea")


def compile_shader():
    tree = ast.parse((ROOT/"Tools/import_water.py").read_text(encoding="utf-8-sig"))
    field = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                 and n.targets[0].id == "FIELD")
    shader = (ROOT/"Tools/porto_water.ush").read_text(encoding="utf-8-sig")
    source = """
#define GetWorldPosition(P) P
#define WSDemote(P) P
#define Texture2DSample(T,S,UV) T.Sample(S,UV)
Texture2D Variation, Coast;
SamplerState VariationSampler, CoastSampler;
float Clock, Beach;
float4 Wake0, Wake1, Wake2, Wake3;
float3 water(float3 Parameters, out float3 WorldNormal, out float Roughness) {
""" + field + shader + """
}
void main(float3 pos:TEXCOORD0, out float4 material:SV_Target0, out float3 normal:SV_Target1) {
    float rough;
    float3 colour=water(pos,normal,rough);
    material=float4(colour,rough);
}
"""
    compiler = sorted(Path("C:/Program Files (x86)/Windows Kits/10/bin").glob("*/x64/fxc.exe"))[-1]
    with tempfile.TemporaryDirectory(dir=ROOT/"output", prefix="water-shader-") as temp:
        path = Path(temp)/"water.hlsl"
        path.write_text(source)
        subprocess.run([compiler, "/nologo", "/WX", "/O3", "/T", "ps_5_0", "/E", "main",
                        "/Fo", path.with_suffix(".bin"), "/Fc", path.with_suffix(".asm"), path], check=True)
        assembly = path.with_suffix(".asm").read_text()
        print("PASS SM5", assembly.count("sample_indexable"), "texture samples")


if __name__ == "__main__":
    verify_atlas()
    compile_shader()
