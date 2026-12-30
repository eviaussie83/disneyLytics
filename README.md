# disneyLytics

Unofficial wait-time planner for the four Walt Disney World theme parks. Not affiliated with or endorsed by Disney.

**Live page:** https://eviaussie83.github.io/disneyLytics/ (once GitHub Pages is turned on for `main`, root folder)

## What the page does

- Shows park time and the current posted wait for each ride.
- For the chosen time of day, shows how often each ride's posted wait was lower or higher an hour later.
- Reads your phone's location (after you press **Use my location**) and gives a walking time to each ride.
- Splits each ride's average day into three FFT fluctuations: long term (slower than 2 hours), medium term (40 to 120 minutes) and short term (15 to 40 minutes).

## Where the data comes from

| File | Contents | Source |
|---|---|---|
| `data/rides.json` | Rides, parks, coordinates | ThemeParks.wiki |
| `data/profile.json` | Usual wait and drop odds per ride and quarter hour | TouringPlans public datasets (2015 to 2021, 14 rides) and ThemeParks.wiki history (Dec 22 to 27, 2026, every ride) |
| `data/components.json` | FFT components of each ride's average day | same |
| `data/bands.json` | Share of a day's variation per band | same |
| `data/places.json` | Attraction and show coordinates | ThemeParks.wiki |

Live waits come from a Supabase database that polls the ThemeParks.wiki live feed once a minute. The page calls three public, read-only database functions with the project's publishable key: `wdw_live_waits` (the latest wait per attraction), `wdw_today_waits` (today's waits on a 5-minute grid, for the same-day correlation network at the bottom of the page) and `wdw_weather_today` (today's hourly weather and forecast for the Orlando parks, from Open-Meteo.com under CC BY 4.0). That key is meant to be public and can read nothing else.

## Rebuilding

- `tools/build.py` assembles `index.html` from `src/page.html`.
- `analysis/build_app_data.py` is the script that produced the files in `data/`. It expects the raw inputs on local paths and is included for reference.

## Limits

- Fourteen rides have a long history; the rest rest on six holiday-week days, so their odds are rough until more data accumulates.
- Posted waits are what the parks display, not measured queue times.
- Walking time assumes paths 1.4 times the straight-line distance at 246 feet a minute (2.8 mph).
