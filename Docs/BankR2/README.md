# Porto bank R2 | Floor plans and multiplayer checks

The three SVGs describe the original R2 layout. Use the same frame on each sheet. World X increases toward the rear, Y to the right. The rear centre is (43, 0, 55) metres in the tested development level.

| Plan | Relative elevation | Gross plate | Layout marks verified |
| --- | ---: | ---: | ---: |
| [Public hall](00.svg) | 0 m | 108 × 90 = 9,720 m² | 96 |
| [Upper gallery](01.svg) | +6 m | 108 × 9 plus two 23 × 45 wings = 3,042 m² | 46 |
| [Lower hall](B1.svg) | −7 m | 90 × 60 = 5,400 m² | 48 |

The gross total is 18,162 m². It includes the stair penetrations. The 190 marks count the original partition, furniture and cover footprints in the first geometry audit.

## Upper exits after the audit

The original upper plan predates the widening. At A (negative Y) and B (positive Y), the office partitions now sit at |Y| 12.30 m. Their collision faces at 12.385 m leave 2.615 m to the stair cores at 15 m, exceeding the 2.40 m target. Keep the end walls and trim clear for the full run between X 35.70 and 42 m. The two cabin entrances remain centred at Y ±18.50 m.

## Network results

Two independent clients joined a dedicated server on the same machine. Each client supplied movement input to its own character. They walked in opposite directions on lanes 1.20 m apart, then swapped lanes. The server repositioned them only before each round.

| Added delay per direction | Loss per direction | Median server ping | Completed crossings |
| --- | ---: | ---: | ---: |
| 40 ± 5 ms | 1% | 119.75 ms | 4/4 |
| 90 ± 15 ms | 5% | 238.75 ms | 4/4 |

The local R2 map SHA-256 for both runs was eee6c96f8642123422863e38d690cb32b1370ae871a08746ecc43fa4c4172715. Both clients and the server observed one reversal of the players’ longitudinal order and both arrivals in every round. In the high-loss run, exit A on the return pass had a 488 ms server sampling gap. The nearest recorded separation along X was 55.29 cm, outside the 35 cm close-sample diagnostic. Both clients recorded the meeting within 3 cm along X. This test covers straight crossings with two players under simulated conditions. It does not measure internet performance or crowd capacity.

## Repeat in an isolated Development copy

The [test files](../../Tests/BankR2/) require the local R2PortoLocalTestZone development map and its assets. The map is maintained separately. The probe stays outside the game source until copied into a reserved test copy.

1. From the project root, reserve a copy with `python -B Tools/Copies.py reserve "R2 network check"`. Set `$copy` to the returned number in PowerShell.
2. Follow the [Bulk procedure](../Rules/Bulk.md) with `--root output/copies/$copy`. Copy `Tests/BankR2/R2NetQA.cpp` into the reserved copy’s `Source/Pryors/Tests`. If absent, copy `Tools/Wait-PryorsModule.ps1` and `Tools/Test-PryorsObjects.ps1` to its Tools directory. Build that copy with `Tools/Build.ps1 -Project "output/copies/$copy/Pryors.uproject"`.
3. Run these commands from the original root. Each run uses three slots, a fresh directory under output and a local server bound to 127.0.0.1.

```powershell
python -B Tools/RunTest.py -n 3 -- Tests/BankR2/run.py $copy 40 5 1
python -B Tools/RunTest.py -n 3 -- Tests/BankR2/run.py $copy 90 15 5
```

4. Review network-review.json in the printed directory. A missing close sample is reported separately from the order reversal and arrival checks. To analyse an existing run, pass its directory and the same three network values to check.py.
5. Close the Bulk session and release the copy with `python -B Tools/Copies.py release $copy`.

See [four- and eight-client results and instructions](GroupCrossings.md) for the group tests.
