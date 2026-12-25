# Marsa · مرسى

**Ships at the Suez Canal, counted from free satellite pictures, from 2017 to today.**

[**Open it**](https://mustafa-elsherif.github.io/marsa-suez/) · [بالعربية](https://mustafa-elsherif.github.io/marsa-suez/ar/) · [README بالعربية](README.ar.md) · [How it works and how well](docs/method.md)

[![The Gulf of Suez from space on two days side by side: 25 ships at anchor on 19 March 2021, and 153 ten days later](docs/pictures/page.webp)](https://mustafa-elsherif.github.io/marsa-suez/)

A European satellite passes over Suez every five days, and anyone may read its pictures. Marsa finds every ship of 100 metres or more in them, measures her, and keeps the count. Pull along the years to see where each one lay on any day.

What the count shows:

- **The Ever Given.** 25 ships lay at anchor south of the canal on 19 March 2021, and 153 on 29 March, when she had closed it for six days.
- **The Red Sea.** From February 2024 the Bitter Lakes, halfway through the canal, held 64% fewer ships than in 2023.
- **The return.** Since August 2026 the lakes have held nearly twice as many ships as in the same months a year before: 22 on average, against 12.

## Can it be believed?

After the program was finished, 24 windows of five kilometres were drawn at random and gone through by eye. They held 103 ships. It found all of them, and marked 3 things that were not ships.

The ships in the lakes also follow the canal's own yearly figures, with a correlation of 0.95 over nine years. The Ever Given, 399.94 metres on paper, comes out at 386.

It has limits, and [the method](docs/method.md) gives them in full. The main ones: a picture is one moment of one day; most days from May to August are left out because the sun shines back from the sea; ships under 100 metres are not counted; and nothing here says who a ship is or why she waits.

## Run it

Python 3.12 or newer. No account and no key are needed.

```sh
pip install git+https://github.com/Mustafa-elsherif/marsa-suez
git clone https://github.com/Mustafa-elsherif/marsa-suez && cd marsa-suez

python -m marsa study                    # what the record says, year by year
python -m marsa day lakes 2021-04-03     # count one day: about 30 MB are read, and every ship is printed
python -m marsa update                   # count what is new since the last day in the record
```

A workflow runs the last one every Monday and publishes the page again.

## How a ship is found

![How it works. Infrared picture: Water swallows the light and steel throws it back (Cloud or glare: day left out). Bright marks: Centre, length, width and heading from the spread of light. Three networks: They vote: ship, cloud, foam or wake (Not a ship). Known objects: Buoys and islets are taken out by a list. The record: 42,000 ships since 2017.](docs/diagrams/how-it-works.webp)

![South of the canal, March 2021. Ships at anchor before the Ever Given ran aground, and six days after.](docs/diagrams/results.webp)

1. Near-infrared light is swallowed by water and thrown back by steel, so hulls stand out as bright marks.
2. Each mark is measured from the spread of its light: centre, length, width and heading.
3. Three small neural networks, trained on 1,207 marks labelled by hand, vote on whether it is a ship or a cloud, foam or a wake.
4. Things that are always there, such as buoys and islets, are taken out by a list, and days of cloud or glare are not counted.

| Folder | What is in it |
|---|---|
| `marsa/` | the program: reading pictures, finding marks, judging them, keeping the record |
| `data/` | the record itself, 42,000 ships in plain tables, [explained here](data/README.md) |
| `site/`, `tools/` | the page and what builds it |
| `train/` | the labels, and the training of the networks |
| `tests/` | drawn ships of known size, real pictures, and the page in a browser |

## Use the record

The tables may be used by anyone. Please name the project and "Copernicus Sentinel data", and see [CITATION.cff](CITATION.cff).

Code under the [MIT licence](LICENSE). Pictures, figures and typefaces are credited in [CREDITS.md](CREDITS.md). Not connected with the Suez Canal Authority. Not for navigation.
