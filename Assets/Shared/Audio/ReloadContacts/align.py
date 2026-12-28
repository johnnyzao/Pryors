"""Place approved PCM contacts on the weapon clock, without stretching or changing gain."""
from pathlib import Path
import shutil
import numpy as np
import soundfile as sf

bank = Path(__file__).parent
# Runtime duration excludes the 140 ms of tail. Boundaries lie in digital silence.
# The AWX master has overlapping decays. Split at quiet zero crossings
# and preserve every sample, except for trailing digital silence.
original = bank.parents[2] / 'Equipment/Weapons/AWX/Audio/Approved/AWX_Reload.wav'
source, rate = sf.read(original, dtype='int16')
assert rate == 48000 and source.ndim == 1
runtime = np.zeros(round(2.94 * rate), dtype='int16')
end = 0
for part, phase in zip(np.split(np.trim_zeros(source, "b"), [33600, 53762, 62894]), (.24, .70, .875, .96), strict=True):
    start = round(phase * 2.8 * rate) - np.argmax(abs(part.astype(float)))
    assert start >= end
    end = start + len(part)
    runtime[start:end] = part
assert np.array_equal(runtime[runtime != 0], source[source != 0])
sf.write(bank / 'Reload_AWX.wav', runtime, rate, subtype='PCM_16')

for name, duration, cuts, contacts in [
    ('MX7', 1.32, [.4], [.23*1.32, .71*1.32]),
    ('R880', .55, [.3], [.74*.55, .92*.55]),
    ('R880_Empty', .55, [.1, .3], [1/24, .74*.55, .92*.55]),
]:
    path = bank / f'Reload_{name}.wav'
    x, rate = sf.read(bank / 'masters' / path.name, dtype='int16')
    assert rate == 48000 and x.ndim == 1
    y = np.zeros(round((duration+.14)*rate), dtype='int16')
    for part, t in zip(np.split(x, [round(c*rate) for c in cuts]), contacts, strict=True):
        first, last = np.flatnonzero(part)[[0,-1]]
        body = part[first:last+1]
        peak = np.argmax(abs(body.astype(float)))
        start = round(t*rate)-peak
        if name.startswith('R880') and t == .74*.55:
            # Leave a short silent gap before the catch, fading only the insertion tail.
            body = body[:peak+round(.025*rate)].copy()
            body[-384:] = np.rint(body[-384:] * np.cos(np.linspace(0,np.pi/2,384))**2)
        assert start>=0 and not y[start:start+len(body)].any()
        y[start:start+len(body)] = body
    sf.write(path,y,rate,subtype='PCM_16')

# These approved edits already use the game clock, including the T-45 original seating.
for weapon in ('MK4A', 'KA47', 'PX9S', 'T45', 'R38'):
    master = bank.parents[2] / 'Equipment/Weapons' / weapon / 'Audio/Approved/Reload' / f'Reload_{weapon}.wav'
    shutil.copyfile(master, bank / master.name)
