"""Every map a player can enter has its loading page: painting, imported texture, caption, tip and both languages."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
read = lambda name: (ROOT / name).read_text(encoding='utf-8-sig')
code, words, tool = read('Source/Pryors/UI/PryorsLoading.cpp'), read('Source/Pryors/Core/PryorsPortuguese.inl'), read('Tools/Menu/import_travel_art.py')
places = re.search(r'enum class EPlace : uint8 \{ None, ([^}]+) \}', read('Source/Pryors/UI/PryorsLoading.h'))[1].split(', ')


def table(function):
    body = code.split(f'* PryorsLoading::{function}(EPlace' if function != 'ArtName' else '* ArtName(EPlace')[1].split('\n}' if function != 'ArtName' else '\n    }\n')[0]
    found, names = {}, []
    for line in body.splitlines():
        names += re.findall(r'case EPlace::(\w+):', line) + (['default'] if 'default:' in line else [])
        if text := re.search(r'return TEXT\("([^"]+)"\)', line):
            found.update(dict.fromkeys(names, text[1]))
            names = []
    return found


art, caption, tip = map(table, ('ArtName', 'Caption', 'Tip'))
for place in places:
    name = art.get(place, art['default'])
    if place not in ('Pipas', 'Marina'):        # the Marina is on standby
        assert name != art['default'], f'{place} has no painting of its own'
    assert (ROOT / f'Assets/Interface/Menu/Travel/{name}.png').exists(), name
    assert (ROOT / f'Content/Pryors/Art/Menu/Travel/{name}.uasset').exists(), f'{name} is not imported'
    assert f'"{name}"' in tool, f'{name} is missing from the import'
    assert place in caption, f'{place} has no caption'
    for text in (caption[place], tip.get(place, tip['default'])):
        assert f'{{TEXT("{text}"),' in words, f'no translation: {text}'

# A packaged level without a page would load over a frozen picture. Menu has the painted wall and MenuBasement is part of it.
for level in re.findall(r'MapsToCook=\(FilePath="/Game/Pryors/Maps/(\w+)"', read('Config/DefaultGame.ini')):
    assert level == 'MenuBasement' or f'Name==TEXT("{level}")' in code, f'{level} has no loading page'
for source, place in (('Core/PryorsLobbyMode.cpp', 'Pipas'), ('Core/PryorsHomeMode.cpp', 'Home'), ('Gameplay/PryorsMapTravel.cpp', 'TestZone')):
    assert f'PryorsLoading::Going(PryorsLoading::EPlace::{place})' in read('Source/Pryors/' + source), source
print('PASS', len(places), 'loading pages')
