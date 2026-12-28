"""Versioned test profiles. Only write isolated PryorsBayProbe files."""
from typing import NamedTuple
from pryors_output import OUTPUT


class Item(NamedTuple):
    id: int
    kind: int
    cell: int
    personal: int = 0
    armor: int = 0
    rarity: int = 1
    count: int = 1
    level: int = 0
    loaded: int = -1
    drill_uses: int = 0


class Profile(NamedTuple):
    credits: int
    reputation: int
    duty: int
    house: int
    arrival: int
    in_bay: int
    pack: tuple
    equipment: tuple
    pouch: tuple
    stash: tuple
    keys: tuple
    bica: int
    table_cash: int


def path(folder, who):
    file = (folder / f"{who}.cmd.profile").resolve()
    if file.parent != folder.resolve() or not file.is_relative_to(OUTPUT.resolve()) or file.parent == OUTPUT.resolve():
        raise ValueError(f"Outside the isolated test folder: {file}")
    return file


def seed(folder, who, *, credits=10000, bag=0, vest=0, plates=0, pills=0,
         rifle=False, utility=False, in_bay=False, duty=0, house=False, stash=(), bica=False,
         table_cash=0, medkits=0, personal=False, drill_uses=0, tools=()):
    equipment = [Item(1, 86, 3, rarity=4)]
    if bag:
        equipment.append(Item(2, max(2, bag), 4, rarity=(0, 1, 1, 3, 4, 5)[bag]))
    if vest:
        equipment.append(Item(3, vest, 2, rarity={7: 1, 8: 3, 9: 4, 10: 5}[vest]))
    if rifle:
        equipment.append(Item(4, 36, 0, rarity=3, loaded=30))  # KA-47
    pack = [Item(5, 19, 0, rarity=1, count=plates)] if plates else []
    if medkits:
        pack.append(Item(8, 17, 1 if plates else 0, rarity=1, count=medkits))
    if utility:
        pack.append(Item(7, 70, 3 if plates or medkits else 0, personal=int(personal), rarity=3))
    tools = tuple(tools)
    if tools:
        if pack or tools != tuple(kind for kind in (100, 101, 106) if kind in tools):
            raise ValueError("Tool fixtures require an otherwise empty backpack and canonical tool order.")
        tool_cells = {100: 0, 101: 1, 106: 3}
        pack.extend(Item(9 + index, kind, tool_cells[kind], personal=int(personal),
                         rarity=3 if kind == 106 else 1,
                         drill_uses=drill_uses if kind == 106 else 0)
                    for index, kind in enumerate(tools))
    pouch = [Item(6, 21, 0, count=pills)] if pills else []
    values = [3, credits, 0, duty, int(house), 1, int(in_bay)]
    for items in (pack, equipment, pouch, stash):
        values.append(len(items))
        for item in items:
            values.extend(item)
    values.append(0)
    assert house or (not bica and not table_cash and not stash)
    assert 0 <= table_cash <= 2_000_000_000
    values.extend((int(bica), table_cash))
    path(folder, who).write_text(",".join(map(str, values)), encoding="ascii")


def read(folder, who):
    fields = iter(map(int, path(folder, who).read_text(encoding="utf-8-sig").split(",")))
    version = next(fields)
    assert version in (1, 2, 3), f"unexpected profile version {version}"
    header = [next(fields) for _ in range(6)]
    containers = []
    for limit in (30, 5, 6, 60):
        size = next(fields)
        assert 0 <= size <= limit, size
        item_fields = 10 if version == 3 else 9 if version >= 2 else 7
        items = []
        for _ in range(size):
            values = tuple(next(fields) for _ in range(item_fields))
            if version == 1:
                item_id, kind, cell, armor, rarity, count, loaded = values
                values = (item_id, kind, cell, 0, armor, rarity, count, loaded, 0)
            if version<3:
                values=values[:7]+(0,)+values[7:]
            items.append(Item(*values))
        containers.append(tuple(items))
    ids = [item.id for items in containers for item in items]
    assert len(set(ids)) == len(ids), f"duplicate identities: {ids}"
    n = next(fields)
    assert 0 <= n <= 6
    keys = tuple(next(fields) for _ in range(n))
    assert all(not key or key in ids for key in keys), keys
    extra = list(fields)
    if version >= 2:
        assert len(extra) == 2 and extra[0] in (0, 1) and 0 <= extra[1] <= 2_000_000_000, extra
        assert header[3] or extra == [0, 0], extra
    else:
        assert not extra or extra == [1] or (
            len(extra) == 2 and header[3] and extra[0] in (0, 1) and 0 < extra[1] <= 2_000_000_000
        ), extra
    return Profile(*header, *containers, keys, *(extra + [0, 0])[:2])
