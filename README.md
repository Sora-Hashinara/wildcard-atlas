# Wildcard Atlas

A persona fusion planner for **Persona 3 Reload**, **Persona 4 Golden** and **Persona 5 Royal**, for the Steam versions on Windows.

Pick a persona, and it tells you step by step how to make it from what you have. It reads your personas and compendium from the running game, and it is made to work well with screen readers such as NVDA.

This is an unofficial fan tool, not connected to Atlus or Sega.

## Download

1. Get the Windows zip from the [latest release](https://github.com/Sora-Hashinara/wildcard-atlas/releases/latest).
2. Unpack the whole zip into a folder of your own.
3. Open `Wildcard Atlas.exe`. Nothing has to be installed.

Windows may warn about an unknown publisher, because the program is not signed. Choose "More info", then "Run anyway".

## Quick guide

1. Start your game and load your save.
2. Open the Atlas and press Alt+R to read your personas.
3. Press Alt+S and type part of a persona's name.
4. Press Alt+P for the persona list, choose one, and press Enter.

The plan appears in the last box, one fusion per line.

## What it can do

- Plan with only the personas you are holding, or with your compendium too.
- Find the fewest fusions, or the lowest cost when it uses the compendium.
- Plan a persona with the skills you choose, and say what to pass on in every fusion.
- Plan the Velvet Room attendants' requests for personas.
- Filter and sort all personas: what you can make now, what is missing from your compendium, skills, affinities and more.
- Work without the game: you can add your personas by hand.
- Remember your settings for each game.

## Safe for your save and free of spoilers

- It only reads the game's memory. It never writes to the game or to your save.
- It works without internet and sends nothing anywhere.
- Names of locked personas and later requests are hidden. You can show them in the settings (F2).

## The full guide

[README.txt](README.txt) explains everything and lists all keys. It also comes with the download.

## Good to know

- Longer plans are not always the shortest possible.
- Persona 3 Reload: the main story only, not Episode Aigis.
- Not covered: passing on traits, Fusion Alarms, fusion accidents, and bonus levels from confidants and social links.
- After a game update the Atlas may say that the version is not supported yet. Adding personas by hand still works then.

## Running from the source

1. Install Python 3.10 or newer.
2. Run `python -m pip install -r requirements.txt`.
3. Open `Wildcard Atlas.pyw`.

The folders:

- `atlas`: the program. Each game has its own `rules_` and `game_` file.
- `tests`: compares the rules with the games' own code, and the planners with exhaustive searches. Some tests need a game running.
- `tools`: makes the data files from extracted game tables, which are not included. `build_exe.py` makes the Windows version.

## Licence

The code is under the [MIT licence](LICENSE). Persona and all names from the games belong to Atlus and Sega.
