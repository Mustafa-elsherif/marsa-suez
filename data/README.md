# The record

Two waters, two tables each, in plain CSV. Times are UTC.

`anchorage/days.csv` and `lakes/days.csv` have a line for each day with a picture.

| Column | Meaning |
|---|---|
| `day`, `time` | when the picture was taken |
| `satellite` | S2A, S2B or S2C |
| `seen` | share of the open water that is inside the picture |
| `cloud` | share of it under cloud or the shadow of cloud |
| `glare` | share of it where sunlight on the waves hides faint things |
| `usable` | whether the day is counted: `yes` or `no` |
| `ships` | ships of 100 m or more |
| `giants` | of these, marks of 290 m or more, which are ships of about 300 m |

`anchorage/ships.csv` and `lakes/ships.csv` have a line for each ship that was found, also on days that are not counted.

| Column | Meaning |
|---|---|
| `day` | the day of the picture |
| `longitude`, `latitude` | the middle of the ship, WGS 84 |
| `length` | metres, usually some 3% short |
| `heading` | degrees from north, 0 to 179: bow and stern look alike at ten metres |
| `sure` | how sure the networks are that it is a ship, from 0 to 1 |

`transits.csv` holds the canal's own figures and where each was reported: `period` is a year or a month, `ships` the transits in it, `source` the article.

## On the page

The same tables lie beside the page, under names such as `data/lakes-ships.csv`. For a program that wants one number there is [`data/latest.json`](https://mustafa-elsherif.github.io/marsa-suez/data/latest.json): for each water, the last day that could be counted, its ships and giants, and the mean of the six counted days before it. It is written again every Monday.
