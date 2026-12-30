WILDCARD ATLAS 1.0.0

A persona fusion planner for Persona 3 Reload, Persona 4 Golden and Persona 5 Royal, for the Steam versions on Windows.
Pick a persona, and it tells you step by step how to make it. It is made to work well with screen readers such as NVDA.

This is an unofficial fan tool. It is not connected to Atlus or Sega.


CONTENTS

1. Starting
2. Quick guide
3. Reading from the game
4. Adding personas by hand
5. Making a plan
6. Choosing skills
7. Velvet Room requests
8. Finding personas: search, filters and sorting
9. Settings and spoilers
10. What is different in each game
11. All keys
12. Good to know
13. If something does not work


1. STARTING

Ready-made version:
- Unpack the whole zip into a folder of your own.
- Open "Wildcard Atlas.exe". Nothing has to be installed.
- Keep the _internal folder next to it.
- Windows may warn about an unknown publisher, because the program is not signed. Choose "More info", then "Run anyway".

Source version:
- You need Python 3.10 or newer, with wxPython and numpy.
- Open "Wildcard Atlas.pyw".


2. QUICK GUIDE

- Start your game and load your save.
- Open the Atlas and press Alt+R. It reads your personas.
- Press Alt+S and type part of a persona's name.
- Press Alt+P for the persona list, choose one, and press Enter.
- The plan appears in the last box, one fusion per line.


3. READING FROM THE GAME

This is the recommended way. Press Alt+R while the game is running with a save loaded.

The Atlas then knows:
- your personas, with their exact levels and skills
- your compendium and its prices
- your yen and your own level
- which personas are still locked
- which Velvet Room requests come next

It only reads the game's memory. It never writes to the game or to your save.

After playing on, press Alt+R again. The Atlas does not update by itself.


4. ADDING PERSONAS BY HAND

This works without the game.
- Type your own level with Alt+N, so plans stay within it.
- Press Alt+B, "Add a persona by hand".
- Type its name, choose it, type its level, and press Enter.

Skills are optional. If you do not set them, the Atlas assumes the skills the persona learns by that level. Skills you passed on yourself are then missing.

To change a persona, choose it in "My personas" (Alt+M) and press Enter. To remove it, press Delete.

By hand, the Atlas cannot know your compendium, your yen or what is locked. So there are no compendium plans and no prices. Personas that have to be unlocked first are left out of plans, unless you add them yourself or show locked names in the settings.


5. MAKING A PLAN

Choose which personas to use with Alt+U:
- Only the personas I'm holding: each one is used once.
- My personas and the compendium: also summons registered personas.

With the compendium, Alt+O chooses between the fewest fusions and the lowest cost.

A plan says what it uses up, what it costs, and what to register again first. Register those personas before you fuse them, or you lose that version.

Plans expect every persona you make to be in the compendium afterwards. The games do that by themselves, but only for the first version of a persona.


6. CHOOSING SKILLS

- Choose a persona in the persona list and press Alt+W.
- Add the skills it should end up with. In the skill list, Enter adds a skill or takes it off again.
- Press Alt+F to find a plan. It says which skills to pass on in every fusion.

A persona can usually be given up to 4 skills, and fewer if it starts with many. The games decide this from how many skills the ingredients have.

You can also let the plan raise personas by up to 5 or 10 levels to learn a skill.

These plans look for the fewest fusions, not the lowest cost. A search stops after 30 seconds.

Keys in the skill window: Alt+S search, Alt+H show, Alt+K skill list, Alt+A add, Alt+W wanted skills, Alt+R remove, Alt+L raise in level, Alt+F find a plan.


7. VELVET ROOM REQUESTS

Press Alt+Q for the personas the Velvet Room attendants ask for. Choose one and press Enter for a plan.
- Persona 3 Reload: Elizabeth's requests about personas.
- Persona 4 Golden: Margaret's requests.
- Persona 5 Royal: Caroline and Justine's requests.

After reading from the game, the list starts on your next request. Later ones stay hidden.


8. FINDING PERSONAS

- Search (Alt+S): by name, arcana or level.
- Show (Alt+H): every persona, only what you can make now, only what is or is not in your compendium.
- Arcana (Alt+C): one arcana or all.
- Sort (Alt+T): name, arcana, level, fewest fusions, lowest cost.
- Hide what I cannot pay for (Alt+Y).
- More filters (Alt+E): learns a skill, how it takes two elements, and in some games its trait or DLC.
- Clear all filters (Alt+I).
- Details (Alt+D): stats, affinities, and the skills it learns with their levels.


9. SETTINGS AND SPOILERS

The Atlas remembers your sorting, filters and other choices for each game. They are in settings.json, next to the program. If the file is missing or damaged, a new one is made.

Press F2 for the settings:
- show the names of locked personas and later requests
- remember your own level and the personas you add by hand
- go back to the default settings

Names of personas you have not unlocked, and later Velvet Room requests, are hidden, because they can spoil the story. If you already know a name, type at least 3 letters of it to find that persona.


10. WHAT IS DIFFERENT IN EACH GAME

Persona 3 Reload:
- The main story only. Episode Aigis is not supported.
- You cannot fuse above your own level, so those personas are left out.
- DLC personas you own but never summoned are used too. Their first summon is free.

Persona 4 Golden:
- Three-persona fusions are included.
- You cannot fuse above your own level, so those personas are left out.

Persona 5 Royal:
- Treasure Demons and their level shifts are included.
- Special Treatment is found in your save. Personas above Joker's level are then included, with their fee. Tick the level box (Alt+K) to leave them out.
- DLC personas you own but never summoned are used too. Their first summon is free.


11. ALL KEYS

Alt+G  Game
Alt+N  Your own level
Alt+R  Read my personas from the game
Alt+M  My personas. Enter changes one, Delete removes one
Alt+B  Add a persona by hand
Alt+V  Remove the selected persona
Alt+S  Search
Alt+H  Show
Alt+C  Arcana
Alt+T  Sort by
Alt+Y  Hide what I cannot pay for
Alt+E  More filters
Alt+I  Clear all filters
Alt+P  Persona list. Enter finds a plan
Alt+F  Find a plan
Alt+W  Plan with chosen skills
Alt+A  Add the persona chosen in the list to my personas
Alt+D  Details
Alt+Q  Velvet Room requests
Alt+U  Which personas to use
Alt+O  Fewest fusions or lowest cost
Alt+K  Level box, Persona 5 Royal only
F2     Settings
Alt+L  The plan


12. GOOD TO KNOW

- Longer plans are not always the shortest possible.
- With more than 8 personas, plans from your own personas use up to 6 of them. With chosen skills in Persona 4 Golden it is up to 5.
- Not covered: passing on traits, Fusion Alarms, fusion accidents, and bonus levels from confidants and social links.


13. IF SOMETHING DOES NOT WORK

- "Not running": start the game and load your save first.
- "This version is not supported yet": a game update has moved things. Adding personas by hand still works.
- A persona is missing from the list: a filter may be on. Press Alt+I.
- To start over with the settings, press F2 and reset them, or delete settings.json.


LICENCE

The program is under the MIT licence, see the LICENSE file. Persona and all names from the games belong to Atlus and Sega.
