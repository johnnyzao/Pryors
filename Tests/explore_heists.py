"""H1 safe access before and after finding a lockpick, using real local input."""
import random

from explore_inventory import house


def run(seed, folder, record):
    rng = random.Random(seed)
    with house(folder, record) as visit:
        h = visit.h
        visit.place(2)
        visit.command("use", 1)
        notice = None
        try:
            h.bay.wait(h.A, "PRYORS_CITY notice=Lockpick required", 10)
        except TimeoutError as error:
            notice = error
        finally:
            visit.command("use", 0)
        refused = visit.command()
        h.check(refused["mode"] == "0" and refused["locks"] == "000", "safe opened without pick")
        visit.verify("safe_refused", refused, h.totals(visit.pack), notice=notice is None)
        if notice is not None:
            raise notice

        visit.open(0, "drawers_open")
        rows = list(visit.boxes[0])
        h.check(h.totals(rows)[h.PICK] == 1, "H1 must supply one pick", rows)
        # Some thieves leave the cash, others take it before or after the tool.
        order = rng.choice(("pick_only", "cash_first", "pick_first"))
        record("plan", order=order)
        first_kind = h.CASH if order == "cash_first" else h.PICK
        rows.sort(key=lambda row: row[1] != first_kind)
        for row in rows:
            if row[1] == h.PICK:
                visit.take(row, "pick_acquired")
            elif order != "pick_only":
                visit.take(row)
        visit.close()

        visit.open(2, "safe_unlocked", consume=True)
        visit.take(rng.choice(visit.boxes[2]), "safe_loot")
        visit.close()
        end = visit.command()
        h.check(end["locks"] == "101" and not h.totals(h.items(end))[h.PICK], "wrong lock or pick state")
        visit.verify("safe_closed", end, h.totals(visit.pack))
