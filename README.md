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

## River depth maps

`depth/` holds the depth maps that the app downloads. Each file is a set of map tiles drawn from a public survey, and its name holds the start of its SHA-256. The app's own repo writes them, so do not edit or delete them here: older versions of the app still ask for the old files.

| Map | Survey |
|---|---|
| Clackamas River | U.S. Geological Survey, laser, September 2024 |
| Sandy River | Oregon state laser survey, September 2012 |
| Nehalem Bay | U.S. Geological Survey, sonar, June 2019 |
| Santiam, North Santiam and South Santiam rivers | U.S. Geological Survey, laser, August and September 2023 |
| McKenzie River | U.S. Geological Survey, laser, July 2021 |
| Middle Fork Willamette River | Oregon Lidar Consortium, laser, September 2015 |

Rivers move, so depths change. These maps are not a guide to safe wading or boating.

## Rivers

[`rivers-v1.json`](https://raw.githubusercontent.com/MrAlias/tailout-counts/main/rivers-v1.json) lists the files in `rivers/`, which hold what the app knows about each river: its line, pools, gauges, usual water, catch, ways to reach it, and the land beside it. The app's own repo writes them, so do not edit or delete them here.

They are worked out from public records of the U.S. Geological Survey, the Oregon Department of Fish and Wildlife, the Forest Service, the Bureau of Land Management, NorWeST and Oregon's state and local governments, and from maps © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). None of them runs or endorses this. Signs and closure orders decide where people may go.

## Fishing reports

[`reports-v1.json`](https://raw.githubusercontent.com/MrAlias/tailout-counts/main/reports-v1.json) holds what the Oregon Department of Fish and Wildlife and fly shops last reported from each river, summed up in the app's own words, with the date and a link to each report. None of them runs or endorses this. `reports-seen.json` remembers which paragraphs of the state's reports were already read, as hashes without their text.
