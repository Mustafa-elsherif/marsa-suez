# Method

What Marsa does with a picture, how well it does it, and where it fails.

## The pictures

Sentinel-2 is a pair of satellites of the European Union's Copernicus programme. One of them passes over Suez every five days at about 08:42 UTC. The surface-reflectance product (level 2A) lies in an open archive as cloud-optimised files, so the program reads only the window it needs, about 30 MB a day instead of 800.

Two bands are used: near-infrared (B08, 10 m a pixel) and the archive's scene classification (20 m) for clouds.

Two waters are counted:

| Water | Box, UTM zone 36N | What it shows |
|---|---|---|
| Suez anchorage | 446–474 km east, 3262–3314 km north | Ships that wait, and others that anchor off Suez |
| Bitter Lakes | 431–462 km east, 3339–3370 km north | Ships in transit, halfway through the canal |

Water is every pixel whose median near-infrared reflectance over ten clear days is below 0.09, kept as a mask in `marsa/masks`. Marks closer to land than 250 m (anchorage) or 60 m (lakes) are not looked at.

## Finding marks

1. Reflectance is stored as 1 to 255 in steps of 0.0008.
2. The sea's own brightness is the median of 32 × 32 pixel squares, smoothed and stretched back to pixels. Half the distance between the 16th and the 84th percentile is its spread.
3. A mark is a connected patch more than 7 steps and 5 spreads above the sea, with at least one pixel 14 steps and 10 spreads above it, and at least 8 pixels large.
4. The hull is the part of the patch above 35% of its brightness, which leaves the wake out. Its second moments give centre, length, width and heading: a uniform bar of length L has variance L²/12 along its axis.

Bow and stern look alike at ten metres, so a heading is only known to within half a turn.

## Ship or not

Clouds, foam, dredgers' pipes and pier heads make marks too. A convolutional network with 40 thousand weights sees a 48 × 48 pixel cut-out around every mark and gives the chance that a ship is in its middle. Three networks trained from different random starts vote; more than half is a ship.

It learned from 1,207 cut-outs labelled by hand, 984 from the anchorage and 223 from the lakes, picked mostly where earlier versions were unsure. In five-fold cross-validation, with no day in two folds, 94% of them come out right. That is a harsh test: most of the labels are the hard cases.

Things that are always there are taken out by a list. A spot counts as fixed when a mark of the same length and heading sits on it on at least one day in twenty; there are 13 such spots in the anchorage and 3 islets in the lakes (`tools/fixed_spots.py`).

## Which days count

A day is used when at least 95% of the open water is in the picture, less than 10% of it is under cloud, and on less than 45% of it the spread of the background is above 4 steps. The last rule is about **sun glint**. Between May and August the sun stands high behind the satellite and the sea shines. On such days the program finds fewer ships than are there:

| Share of the lakes with an uneven background | Ships found, against the mean of calm days |
|---|---|
| below 15% | 1.00 |
| 15–30% | 0.99 |
| 30–50% | 0.98 |
| 50–70% | 0.74 |
| above 70% | 0.50 |

The limit of 45% keeps the count level. It costs most of the summer: 407 of 650 days remain at the anchorage and 285 of 627 in the lakes.

## How often it is right

Thirty windows of 5 × 5 km were drawn at random from usable days, 18 at the anchorage and 12 in the lakes, and gone through by eye with all marks visible. These windows were used to tune the measurement and the list of fixed spots, so they are not a test. For a test, 24 more windows with at least two ships each were drawn after everything was fixed. They held 103 ships of 100 m or more. The program found all of them and marked 3 things that are not ships: a floating pipe and two pieces of a jetty. A sample of this size cannot rule out that up to 3 ships in 100 are missed.

**Length** is checked with one ship whose length is known. The Ever Given (399.94 m) lay in the Great Bitter Lake from 29 March to 7 July 2021 and is in 18 pictures. The median of the measured lengths is 386 m, 3.4% below the truth, which is why a "giant" of 300 m is a mark of 290 m or more. Drawn ships of 80 to 400 m come out within 3%.

## From ships in the lakes to ships a day

The canal publishes yearly transits. For the nine years from 2017 to 2025, the mean number of ships in the lakes and the official number of ships a day have a correlation of 0.95. The straight line

> ships a day = 15.4 + 1.35 × ships in the lakes

predicts a year from the other eight with a typical miss of 5 ships a day. The base is not zero because convoys leave the lakes nearly empty at some hours, and the satellite always comes at the same one.

The official figures and where each comes from are in `data/transits.csv`. The figures for 2017 to 2019 are rounded to hundreds by the source. Months are shown on the page and were not used in the fit.

The 95% ranges come from drawing the days again with replacement 4,000 times, the p-values from dealing the days again into two groups.

| Comparison | Change | p |
|---|---|---|
| Ships in the lakes, 2023 → February 2024 to December 2025 | −64% | < 0.001 |
| Ships in the anchorage, same periods | +3% | 0.63 |
| Ships of about 300 m or more in the anchorage, same periods | −80% | < 0.001 |
| Ships in the lakes, 1 August to 18 December, 2025 → 2026 | +89% | < 0.001 |

## What it cannot say

- One picture is one moment. A day with two ships in the lakes and the next with twenty can both be normal.
- The timetable of the convoys has changed over the years, and that moves the count at 08:42 without any change in traffic.
- Ships under 100 m are recorded but not counted. Hulls near 100 m can fall on either side of the line.
- Two ships side by side within 20 m, as in ship-to-ship transfers, may be one mark.
- Some ships anchored at Suez bunker, wait for orders or are laid up. A full anchorage is not a queue.
