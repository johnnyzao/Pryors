"""Seeded Development playtests and the files required to review their results."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    slots: int
    log: str
    steps: tuple
    dependencies: tuple


CITY = ("Tests/open_bay.py", "Tests/heist_network.py", "Tests/journey_profile.py",
        "Tests/pryors_editor.py", "Tests/pryors_output.py", "Source/Pryors/Tests/HeistNetwork.inl")
PAIR = ("Tests/Walkthrough.ps1", "Tests/Queued.ps1", "Tools/Invoke-PryorsEditor.ps1",
        "Source/Pryors/Tests/PryorsWalkthrough.cpp")
SCENARIOS = {
    "inventory": Scenario(1, "thief.log", ("inventory_open", "stack_transfer", "inventory_reopen",
                                           "stack_transfer", "inventory_closed"), CITY),
    "heists": Scenario(1, "thief.log", ("safe_refused", "drawers_open", "pick_acquired", "safe_unlocked",
                                       "safe_loot", "safe_closed"), CITY + ("Tests/explore_inventory.py",)),
    "vehicles": Scenario(2, "road.log", ("road_peers", "road_prediction"),
                         PAIR + (".agents/skills/pryors-driving-tests/scripts/road.py",
                                 "Source/Pryors/Gameplay/Vehicles/PryorsCar.h")),
    "multiplayer": Scenario(2, "balcony.log", ("case_replication", "case_recovery"),
                            PAIR + ("Source/Pryors/Tests/PryorsBalconyTest.cpp",)),
    "combat": Scenario(3, "respawn.log", ("respawn", "shot_damage", "shot_camera"),
                       ("Tests/RespawnNet.ps1", "Tools/Invoke-PryorsEditor.ps1",
                        "Source/Pryors/Tests/PryorsRespawnNet.cpp")),
}
EXPLORATIONS = {"explore_" + area: area for area in ("trade", *SCENARIOS)}


def dependencies(name):
    area = EXPLORATIONS[name]
    deps = CITY + ("Tests/heist_tier_one.py", "Tests/economy.py") if area == "trade" else SCENARIOS[area].dependencies
    if "Tools/Invoke-PryorsEditor.ps1" in deps:
        deps += ("Tools/Confirm-PryorsEditor.ps1",)
    return (f"Tests/{name}.py", *deps)


def next_seed(selected, groups):
    """Choose one common seed, filling gaps left by partial campaigns."""
    seen = {name: set() for name in selected}
    for group in groups:
        if group["test"] in seen and group["mode"] == "editor" and group["last_confirmed"]:
            seen[group["test"]].add(group["seed"])
    seed = 0
    while seen and all(seed in seeds for seeds in seen.values()):
        seed += 1
    return seed


def require_steps(area, events):
    checks = iter(e.get("name") for e in events if e.get("action") == "check")
    for step in SCENARIOS[area].steps:
        if step not in checks:
            raise ValueError(f"{area}: missing or out-of-order check {step}")
