import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))
from common import Matine  # noqa: E402
import shapes  # noqa: E402
kit = Matine(__file__)
kit.done(lambda lod: {"Body": shapes.PlasticChairRed(kit, lod)})
