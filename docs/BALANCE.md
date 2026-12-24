# Balance notes

Everything here is one bot against another. It compares levels, packs and seats with each
other. It does **not** say how hard the game is for a person: mirrored bots share the same
blind spots, never get bored, never bluff and never misread the board. Difficulty needs
people at the table.

## Commands

From the folder that holds `project.godot`:

```sh
GODOT="/Applications/Godot.app/Contents/MacOS/Godot"
"$GODOT" --headless --path . --quit-after 100 --script tests/rules.gd      # rules, about 10 s
"$GODOT" --headless --path . --quit-after 100 --script tests/balance.gd    # everything below, about 1 min
"$GODOT" --headless --path . --quit-after 100 --script tests/balance.gd -- --scale 5 --only levels
"$GODOT" --headless --path . --quit-after 100 --script tests/balance.gd -- --scale 5 --only packs
"$GODOT" --headless --path . --quit-after 100 --script tests/balance.gd -- --scale 5 --only packs --from 100000
"$GODOT" --headless --path . --quit-after 100 --script tests/balance.gd -- --scale 5 --only packs --level storm
"$GODOT" --headless --path . --quit-after 100 --script tests/balance.gd -- --scale 3 --only speed
```

`--from` moves the seeds, so two runs are independent samples. The same command always prints
the same results, apart from times. A draw counts as half a win. "You" is seat 0, which leads
odd rounds. All numbers below are from Godot 4.7.2 on a MacBook Air M3.

## Levels, Even Keel pack on both sides

| First v second | Matches | As you | As rival | Both seats | Standard error |
|---|---:|---:|---:|---:|---:|
| keeper v apprentice | 1500 | 82.3% | 81.0% | 81.7% | 1.3% |
| storm v apprentice | 160 | 83.8% | 81.9% | 82.8% | 4.0% |
| storm v keeper | 240 | 46.2% | 60.0% | 53.1% | 3.2% |
| apprentice mirror | 1000 | 60.6% | | | 1.6% |
| keeper mirror | 1000 | 39.1% | | | 1.6% |
| storm mirror | 60 | 46.7% | | | 6.5% |

- Apprentice to keeper is a large step. Keeper to storm is a small one: 53% here is within
  one standard error of level. Treat storm as "a keeper that checks your answer first", not
  as a wall.
- More search did not help storm. Doubling the turns it checks and the hands it imagines
  gained nothing measurable, so the limit is its judgement of a position, not its speed.

## Packs, keeper level on both sides

Points for the pack on the left when it sits in your seat, 1000 matches a cell, +-1.6%.
Two independent samples, seeds from 0 / from 100000.

| You \ Rival | Even Keel | High Water | Dry Season |
|---|---:|---:|---:|
| Even Keel | 39.1 / 38.3 | 57.3 / 53.3 | 43.9 / 42.1 |
| High Water | 45.1 / 40.6 | 50.7 / 47.3 | 46.9 / 45.2 |
| Dry Season | 45.0 / 40.8 | 47.8 / 42.2 | 50.4 / 44.6 |

| Both seats together | Sample 1 | Sample 2 | Average length |
|---|---:|---:|---:|
| Even Keel v High Water | 56.1 to 43.9 | 56.3 to 43.7 | 5.7 rounds |
| Even Keel v Dry Season | 49.5 to 50.5 | 50.6 to 49.4 | 6.1 rounds |
| High Water v Dry Season | 49.6 to 50.4 | 51.5 to 48.5 | 5.2 rounds |

- Every pairing that involves a new pack lands between 40 and 60 in both seats.
- The one cell outside is the Even Keel mirror, 38 to 39% for your seat. That pack is the taught
  opening and stays as supplied. The same mirror gives your seat 60.6% when both sides play
  greedily, so the lean comes from how well the opening is answered, not from a fixed bonus.
- The two seats of a pack hold different opening hands on purpose. They were chosen by
  simulation to level the seats. Change a hand and these tables have to be run again.

### The same packs at other levels

The packs were tuned at keeper level. They hold up less well elsewhere.

| You \ Rival | Even Keel | High Water | Dry Season |
|---|---:|---:|---:|
| **Storm**, 60 a cell, +-6.5% | | | |
| Even Keel | 46.7 | 40.8 | 45.8 |
| High Water | 50.0 | 70.8 | 57.5 |
| Dry Season | 52.5 | 52.5 | 33.3 |
| **Apprentice**, 1000 a cell, +-1.6% | | | |
| Even Keel | 60.6 | 46.5 | 70.8 |
| High Water | 75.5 | 70.2 | 76.2 |
| Dry Season | 51.4 | 50.7 | 53.8 |

At storm level every pairing of different packs still totals 45 to 55 over both seats, while
the High Water and Dry Season mirrors lean by seat. Between two greedy players High Water is
the strongest pack (64.5% against Even Keel, 62.7% against Dry Season) and the first seat gains.
A new player with High Water against the apprentice should expect an easier evening.

## Match length

Keeper level, 9000 matches: round 3 1%, round 4 15%, round 5 35%, round 6 26%, round 7 14%,
round 8 6%, round 9 2%, round 10 1%. Draws 4.4%. The average winning margin is 3.8 light.
Apprentice mirrors with the Even Keel pack run longer, 6.83 rounds on average.

## Cards

Keeper level, the same 9000 matches. Copies in the pack, plays per match, and the share of
copies reaching the hand that were played. No card went unplayed in any pack.

| Card | Even Keel | High Water | Dry Season |
|---|---|---|---|
| Stormray | 2, 0.76, 86% | 3, 1.10, 94% | none |
| Ember Ram | 2, 0.73, 88% | none | 3, 1.18, 91% |
| Reef Shell | 2, 0.75, 89% | 2, 1.02, 95% | 1, 0.34, 86% |
| Dune Fox | 2, 1.33, 94% | 1, 0.32, 83% | 3, 1.69, 93% |
| Mist Owl | 2, 1.26, 89% | 3, 1.62, 93% | 1, 0.33, 81% |
| Kiln Beetle | 2, 0.76, 88% | none | 3, 1.14, 90% |
| Cloudburst | 2, 0.72, 63% | 3, 1.19, 66% | 1, 0.17, 42% |
| Sunbreak | 2, 0.41, 50% | 1, 0.15, 39% | 3, 1.10, 60% |
| Starfall | 2, 0.60, 70% | 2, 0.91, 87% | 2, 0.63, 76% |
| Kelp Wrap | 2, 0.99, 87% | 3, 0.88, 77% | 1, 0.65, 92% |
| Signal Spire | 2, 1.14, 80% | 3, 1.12, 76% | 3, 1.57, 84% |
| Crosswind | 2, 0.57, 67% | 3, 1.01, 69% | 3, 1.04, 68% |

- Weather cards wait in the hand most often. Shape changes the weather for free (2.8 times a
  match), so a weather card has to earn its place. Sunbreak in the Even Keel pack is the least
  used card there: half the copies drawn are never played.
- Energy is rarely wasted: 0.21 to 0.30 left over a round.

Crews that stood on the table at least once in a match, opening crew included:

| Crew | Even Keel | High Water | Dry Season |
|---|---:|---:|---:|
| Stormray | 80% | 87% | none |
| Ember Ram | 80% | none | 89% |
| Reef Shell | 63% | 79% | 34% |
| Dune Fox | 100% | 32% | 100% |
| Mist Owl | 95% | 83% | 33% |
| Kiln Beetle | 62% | none | 89% |

## Initiative

- The side with the last word takes more light in 53% of rounds, the side that led in 22%,
  and 24% are level.
- The winner had the last word in the final round in 63% of decided matches.

The last word is worth a lot, which is why it has to keep alternating. The prototype notes
record 76 wins in 80 for the rival when it always moved last.

## Thinking time

One action at a time on a quiet machine, `--only speed --scale 3`:

| Level | Calls | Average | 95th percentile | Longest |
|---|---:|---:|---:|---:|
| apprentice | 1130 | 0.2 ms | 0.4 ms | 0.7 ms |
| keeper | 1211 | 0.6 ms | 2.6 ms | 5.1 ms |
| storm | 1394 | 17.9 ms | 44.3 ms | 87.2 ms |

These are wall times. With several renders running beside it, storm's longest call went past
300 ms, so the game asks on a worker thread.

## What the rival may know

Its own hand, the board, both scores, the size of your hand, and which cards of your pack have
not been played yet. It never reads which of those are in your hand, or either draw order.
`tests/rules.gd` deals the hidden cards again and requires the same move from every level.
No level changes a cost, a stat, energy or a draw.

## Still open

- No person has been measured yet. Ask new players which level felt fair before changing
  numbers here.
- The Even Keel opening favors a careful rival. If that shows up with people, the opening hand
  of the rival seat is the lever, at the price of the recorded test results.
