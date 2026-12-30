"""Fit supplied by the site owner, in the unscaled Porto22 local frame."""
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'Pryors.uproject').is_file())
HOST = ROOT/'Assets/Maps/PortoGaia/CasaDaMusica/CasaDaMusica.json.gz'
FIT = (2.00,1.75,1.32)
# Align pours to the local facade. The installed actor supplies world yaw and location.
YAW_DEGREES = 0.
