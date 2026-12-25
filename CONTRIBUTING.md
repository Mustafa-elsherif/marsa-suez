# Helping

The most useful thing is a ship that was missed or a mark that is not a ship. Open an issue with the day, the water (anchorage or lakes) and the place on the page.

To work on the code:

```sh
python -m venv .venv && . .venv/bin/activate
pip install --require-hashes -r requirements.lock
pip install --no-deps --no-build-isolation -e .
ruff format --check . && ruff check . && mypy && pytest -q
python tools/build_site.py dist && python tests/browser_smoke.py dist
```

A change to how ships are found has to be measured. Say in the pull request how it does on the labels (`train/train.py` prints the five-fold score) and count some days again with `python -m marsa update --help`. The record in `data/` is written by the program and never by hand.

Text on the page is in `site/text`, once in English and once in Arabic. Change both.
