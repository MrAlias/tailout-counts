# Tailout fish counts

Daily counts of adult salmon and steelhead at two places in northwest Oregon, in one file that the Tailout fishing app downloads: [`passage.json`](https://raw.githubusercontent.com/MrAlias/tailout-counts/main/passage.json).

| Place | Counted by | From |
|---|---|---|
| North Fork Dam, Clackamas River | [Portland General Electric](https://portlandgeneral.com/about/recreation-fish-wildlife/fish-counts/clackamas-fish-counts) | 2022 |
| Willamette Falls | [Oregon Department of Fish and Wildlife](https://myodfw.com/willamette-falls-fish-counts) | 2021 |

The counts are theirs. This repo only gathers them, and neither organization runs or endorses it. Go to their pages for the official figures: recent counts are often corrected.

## How it works

`update.py` reads both sites, and `.github/workflows/update.yml` runs it every Thursday evening Pacific time. If days go missing or old totals jump, the run fails and the old file stays. The Actions tab lists every run, and can start one by hand.

To run it yourself, with Python 3.13:

```sh
pip install --require-hashes -r requirements.txt
python3 update.py
```

## The file

`places` holds `northFork` and `falls`. Each has `through`, the last day counted, and `runs`. A run has the first and last day of its season (`from` and `to`, as month-day) and `years`, named by the year the season starts. A year has `counts`, one number per day from the first day of the season, and `hatchery`, the share of fish with a clipped fin.

A `null` is a day nobody counted. Seasons that the agencies no longer list keep the 0 they were saved with. Negative numbers are ODFW's own corrections. Seasons before the first full one are left out.

## Rules and closures

[`rules-v1.json`](https://raw.githubusercontent.com/MrAlias/tailout-counts/main/rules-v1.json) holds the fishing rules and closed areas that the app shows, in plain words. `checked` is the last day they were compared with ODFW's updates and the closure orders. It is written by a script in the app's own repo, so do not edit it here.

This is not an official source. Go by [ODFW's regulations](https://myodfw.com/articles/regulation-updates), the closure orders and the posted signs.
