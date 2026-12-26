# Initial journey

Run the commands from the root that contains `Pryors.uproject`. Each script uses a temporary folder in `output/`. The captures requested with `--capture` are kept in `output/<pasta>`.

## Rules without the engine

```powershell
python -B Tests/journey_rules.py
python -B Tests/journey_rules.py --current
python -B Tests/journey_rules.py --quota
python -B Tests/journey_rules.py --disk
```

The default checks the full Journey contract when its storage API exists. On a tree without that API it tests the current game rules and reports `INCOMPLETE` (exit 3) if those pass. A failing assertion still fails the run. Use `--current` to target the current home storage, inventory, travel permissions, settlement, shop and police rules. The full suite remains in `Journey.cpp`. No archived implementation is substituted for game code. For a pre-rename source snapshot use its matching test harness.

By default, or with `--original`, the applicable police contract checks 450 per arrest, 5 000 per 30 minutes and no additional restriction on slots. The option `--quota` checks the police table of `Docs/Future/Prompt-Lobby-Shop-BlackMarket.md` with 20% of the seizures, 10 000 per 30 minutes and one slot for every four people, with a minimum of one. The option only changes the expectations of the test.

The script uses MSVC and compiles the real files of the grid, profile, shops and storage. It isolates the pure functions for salary, magazines and travel. `CoreMinimal.h` in this folder adapts the data types used by the tests. The house purchase uses a simulated save to cause the failure and check that the balance is restored. The profile tests also compare the CSV prepared by the Python scripts with the decoder and the encoder of the game.

The option `--disk` requires the Windows persistence implementation. It reports `INCOMPLETE` when the selected profile has no FProfileDisk. It uses the profile saving code, with an adapter for the Unreal file functions and an empty temporary folder. It tests two instances of the profile, blocking of the replacement, recovery after an interruption, preservation of the active Base-v1 wallet, backup of malformed profiles and rejection of an outdated recovery record.

For a historical source tree, use its matching test harness with `--source`. `--overlay` is meant for the provisional contracts and omits the functions that do not exist in those contracts. Use `--disk` separately for current Windows persistence checks.

Current profiles use version 2 to preserve personal ownership and drill wear. The game also reads version 1. The shop checks keep retired item 6 unavailable, cover the common first backpack and verify all three heist tools. Pouch tests cover cash limits and two-cell supplies. These tests cover rule and persistence code, not level loading or menu integration.

## Journeys in Unreal Development

Use the project queue. Before running, confirm that the Development module has the same changes as the scripts and that there are at least 5 GB free. With a build in progress, the limit is two test instances in total. Without a build it is four.

```powershell
python Tools/RunTest.py -n 1 -- Tests/journey_lobby.py --development --arrival full
python Tools/RunTest.py -n 1 -- Tests/journey_house.py --development
python Tools/RunTest.py -n 1 -- Tests/economy_solo.py --development
python Tools/RunTest.py -n 1 -- Tests/field_inventory.py --pouch
python Tools/RunTest.py -n 1 -- Tests/field_inventory.py --reload
python Tools/RunTest.py -n 2 -- Tests/journey_net.py --development
python Tools/RunTest.py -n 2 -- Tests/economy.py --development
python Tools/RunTest.py -n 3 -- Tests/open_bay.py --development
python Tools/RunTest.py -n 3 -- Tests/plates_network.py --development
```

- The lobby also accepts `--arrival skip` to skip the arrival with Esc. Without the option, it starts directly in the lobby.
- The house opens twice with the same profile. It checks the balance, the identity of the two weapons and the storage after restarting.
- `economy_solo.py` interrupts the test process itself during an active visit and confirms the balance, the loss of the backpack and the protection of the pouch on starting again.
- `journey_net.py` starts with two players, checks a single crate, the pickup by the other player and the inventories after a restart. Then it uses a save marked as an interrupted visit and enters the TestZone with the same profile.
- `economy.py` and `open_bay.py` accept `--quota` for the police variant indicated above. The second uses three processes, one of them a local server. The mask count measures the replicated role. The appearance of the mask requires inspection in Unreal.
- To photograph the backpacks, use `python Tools/RunTest.py -n 2 -- Tests/backpacks.py --development --capture mochilas` with a new folder per run.
