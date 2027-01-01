# Porto bank R2 group crossings

The Aliados EN test map had SHA-256 `f976e830bd1b70ba9460c9310022cc73b440528a8f079c2dbdf1ae8cccb454cd`. The current development level can differ. The runner records the map hash and checks it again at the end.

## Results on Aliados EN

Each scenario used one local dedicated server and four or eight independent Development clients. The server placed the teams on opposite sides before each round. Each client supplied its own movement input. Four rounds reversed the direction and exchanged exits A and B. The server measured the time from the shared start signal to 445 cm of longitudinal progress.

| Clients | Profile | Arrivals | Median time | Median relay delay up / down | Observed drops up / down |
| --- | --- | ---: | ---: | ---: | ---: |
| 4 | Clean | 16/16 | 2,364 ms | 0.037 / 0.029 ms | 0 / 0 |
| 4 | Loss | 16/16 | 2,421 ms | 60.094 / 54.983 ms | 95 of 5,046 / 112 of 4,897 |
| 8 | Clean | 32/32 | 2,380 ms | 0.036 / 0.043 ms | 0 / 0 |
| 8 | Loss | 32/32 | 2,426 ms | 57.296 / 54.021 ms | 201 of 10,099 / 209 of 9,993 |

All clients observed the full group. No disconnects were recorded in these runs. With impairment the largest sampled position discrepancy after settling was 0.02 cm. Movement comparisons use the nearest server sample within 100 ms. They include sampling error.

The loopback relay holds datagrams for at least 50 ms and randomly discards 2% in each direction in the loss profile. The clean profile uses the same relay with neither impairment. Delays measure relay residence time, not ping. The first completed clean runs had server sampling gaps of 5,568 and 1,965 ms. Both were repeated in full. The maximum gap in the four reported runs was 135 ms. The shared machine and small sample limit extrapolation to internet play.

## Repeat on the checked-out map

Follow the [isolated copy setup](README.md#repeat-in-an-isolated-development-copy) using `R2Groups.cpp` instead of `R2NetQA.cpp`. Reserve a fresh copy without another BankNetProbe registration. Run from the main project root on Windows with the reserved copy number in `$copy`.

```powershell
foreach ($profile in 'clean','loss') {
    python -B Tools/RunTest.py -n 5 -- Tests/BankR2/groups.py $copy 4 $profile
    python -B Tools/RunTest.py -n 9 -- Tests/BankR2/groups.py $copy 8 $profile
}
```

The runner prints the output directory. Review server.log, client logs, delay.csv, map.txt, summary.json and metrics.json. Check the largest sampling interval per round before interpreting the timings. Run `groups_check.py <directory> <client-count>` and `groups_metrics.py <directory>` to replay the checks without starting Unreal.

## Normal entry

The R2 game mode checks the actual square start locations before spawning players. The separate entry checks on Court and Aliados EN used eight clients each, without crossing setup or a test teleport. Each recorded eight distinct controlled characters, no failed spawns and at least 132 cm between character centres. These results cover normal arrival separately from the timed crossings.
