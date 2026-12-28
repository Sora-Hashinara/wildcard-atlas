# Wildcard Atlas

A persona fusion planner for Persona 3 Reload, Persona 4 Golden and Persona 5 Royal (Steam versions). You pick a persona, and it tells you step by step how to make it from the personas you have. It is built to work well with screen readers such as NVDA.

This is an early test, version 0.1.0. It is an unofficial fan tool, not connected to Atlus or Sega.

## What it does

- Plans fusions from the personas you are holding, or from those and your compendium.
- Finds the fewest fusions, or the lowest cost with the compendium.
- Plans personas with the skills you choose, and says what to pass on in every fusion.
- Lists the Velvet Room requests for personas and plans them.
- Filters and sorts all personas: what you can make now, what is not in your compendium, arcana, skills, affinities and more.
- Hides the names of locked personas and later requests, so it does not spoil the story.
- Works without internet.

## Installing

1. Install Python 3.10 or newer from python.org, on Windows.
2. In this folder, run `python -m pip install -r requirements.txt`. This installs wxPython and numpy.
3. Open `Wildcard Atlas.pyw`.

## Using it

### Reading from the game (recommended)

For the best experience, start the game, load your save, and press Alt+R in the Atlas. It then knows your personas with their exact levels and skills, your compendium and its prices, your money and level, and what is still locked. It only reads the game's memory. It never writes to the game or to your save.

After playing on, press Alt+R again. The Atlas does not update by itself. If a game update moves things, it says that the version is not supported.

### Adding personas by hand

This works without the game. Type your own level (Alt+N), then add personas (Alt+B). Compendium plans and prices need the game.

### Making a plan

1. Search for a persona (Alt+S) and choose it in the persona list (Alt+P).
2. Press Enter for a plan, or Alt+W to choose skills first.
3. The plan appears in the last box (Alt+L), one fusion per line.

### Settings

Your choices are remembered for each game. Press F2 to show locked names, to stop remembering personas you added by hand, or to go back to the default settings.

[README.txt](README.txt) has all keys and details.

## Good to know

- Longer plans are not always the shortest possible.
- Persona 3 Reload: the main story only, not Episode Aigis.
- Not covered yet: passing on traits, Fusion Alarms, fusion accidents, and bonus levels from confidants and social links.

## For developers

- `atlas` is the program. The rules for each game are in `rules_p3r.py`, `rules_p4g.py` and `rules_p5r.py`.
- `tests` compares the rules with the games' own code and the planners with exhaustive searches. Some tests need the game running.
- `tools` makes the data files from extracted game tables. Those tables are not included.

## Licence

The code is under the MIT licence, see [LICENSE](LICENSE). Persona and all names from the games belong to Atlus and Sega.
