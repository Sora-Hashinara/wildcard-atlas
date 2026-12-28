Wildcard Atlas 0.1.0 (early test). A persona fusion planner. Unofficial fan tool, not connected to Atlus or Sega.
Start: open "Wildcard Atlas.pyw". It needs Python 3 with wxPython, and numpy for Persona 4 Golden and for plans with chosen skills.
Games: Persona 5 Royal, Persona 4 Golden and Persona 3 Reload (all on Steam). Choose with Alt+G at the top. It starts with the one that is running, otherwise with the last one you used.
Persona 4 Golden: three-persona fusions are included. A persona above your own level cannot be fused there, so those are left out. There is no trait or DLC filter. Held-only plans use the fewest of your personas.
Persona 3 Reload: the main story. Episode Aigis is not supported. A persona above your own level cannot be fused there either, so those are left out.
Reading from the game (recommended): for the best experience, start the game, load your save and press "Read my personas from the game" (Alt+R). The Atlas then knows your personas with their exact levels and skills, your compendium with its prices, your yen and level, what is still locked, and which Velvet Room request is next. It only reads the game's memory. It never writes to the game or to your save.
 It works with the Steam versions. If a game update moves things, the Atlas says that the version is not supported; you can still add personas by hand. After playing on, press Alt+R again, because the Atlas does not update by itself.
Adding personas by hand: this works without the game. Type your own level (Alt+N), then press "Add a persona by hand" (Alt+B). Search for the persona, choose it, type its level and press Enter. Its skills are optional: without them the Atlas assumes the skills it learns by that level, so skills you passed on are missing.
 To change one, choose it in My personas and press Enter. To remove one, press Delete.
 By hand the Atlas cannot know your compendium, your yen, what is locked or your confidant ranks. So there are no compendium plans or prices. Personas that have to be unlocked first are left out of plans, unless you add them yourself or show locked names in the settings. The Atlas remembers the personas you add by hand for the next time.
Settings: the Atlas remembers your sorting, filters and other choices for each game, and the window size. They are in settings.json next to the program (or in your application data folder if it cannot write there). If the file is missing or damaged, a new one is made.
 Press F2 for the settings window: show the names of locked personas and later requests, remember the personas you add by hand, and go back to the default settings.
No spoilers: the names of personas you have not unlocked, and Velvet Room requests that are not open yet, are hidden. If you already know the name of a persona, type at least 3 letters of it in a search box to find it. You can show all names in the settings.
Two ways to plan:
 Only the personas I'm holding: every persona is used once. Always the fewest fusions possible.
 My personas and the compendium: also summons registered personas, for the fewest fusions or the lowest cost. In rare cases a slightly shorter chain exists.
The persona list can be filtered and sorted:
 Show: every persona, can be made now, not in my compendium, can be made now and not in my compendium, in my compendium.
 Arcana: one arcana or all. Sort by: name, arcana, level, fewest fusions, lowest cost. Hide what I cannot pay for.
 "Can be made now" follows the two Use options and the level box, and leaves out locked personas.
Special Treatment (Strength confidant, rank 5) is detected from your save. With it, personas above Joker's level are included and their fee is shown. Tick the level box to leave them out. Personas above Joker's level can be summoned without a fee.
More filters (Alt+E): learns a skill, has a trait, up to two elements (nulls, resists, not weak and so on), and DLC. "Leave DLC personas out" also keeps them out of plans.
Owned DLC personas you have never summoned are used in plans; the first summon of each is free.
Details of this persona (Alt+D): stats, affinities, trait, and the skills it learns with their levels.
Plan with chosen skills (Alt+W): pick a persona in the persona list, press Alt+W, add the skills it should end up with, then find a plan. The plan says which skills to pass on in every fusion.
 A persona can usually be given up to 4 skills by fusion, fewer if it starts with many. The game decides this from how many skills the ingredients have.
 In the skill window: Alt+S search, Alt+H show, Alt+K skill list (Enter adds or takes off a skill), Alt+A add, Alt+W wanted skills (Delete removes one), Alt+R remove, Alt+L raise personas in level to learn a skill, Alt+F find a plan.
 These plans follow the Use option and the level box, look for the fewest fusions, and stop after 30 seconds. Longer chains are not always the shortest possible.
Velvet Room requests (Alt+Q): the personas with a skill that Margaret (Persona 4 Golden) or Caroline and Justine (Persona 5 Royal) ask for, one per rank. It starts on your next one once your save has been read; later ones are hidden. Pick a line and press Enter for a plan. If nothing works, it also tries raising personas by up to 10 levels. Works without internet.
 In Persona 3 Reload the button lists Elizabeth's requests about personas: some want a skill, some a level, some one persona. It shows which are done and which come first, tells you if you already have what she wants, and otherwise looks for a plan.
Keys: Alt+G game, Alt+N your own level, Alt+R read from the game, Alt+M my personas (Enter changes one, Delete removes one), Alt+B add a persona by hand, Alt+V remove, Alt+S search, Alt+H show, Alt+C arcana, Alt+T sort, Alt+Y hide what I cannot pay for, Alt+E more filters, Alt+I clear all filters, Alt+P persona list (Enter finds a plan), Alt+F find a plan, Alt+W plan with chosen skills, Alt+Q Velvet Room requests, Alt+A add the persona chosen in the list to my personas, Alt+D details, Alt+U which personas to use, Alt+O fewest fusions or lowest cost, Alt+K level box, F2 settings, Alt+L the plan.
Compendium plans expect each persona you make to be in the compendium afterwards. The game registers new personas by itself.
Not covered yet: passing on traits, Fusion Alarms, fusion accidents and skill changes, bonus levels from confidants and social links.
Files: atlas (the program), tools\build_p5r_data.py (makes the data file from the extracted tables), tests.
