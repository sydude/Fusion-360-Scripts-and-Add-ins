SyScriptsPanel

INSTALL
1. Unzip the package and keep the SyScriptsPanel folder intact.
2. In Fusion's Scripts and Add-Ins dialog, use + / Script or add-in from device
   to select the SyScriptsPanel folder. Run it and enable Run on Startup.
   Alternatively copy the folder into your API/AddIns folder and restart Fusion.
3. Look for Scripts after Inspect and before Insert on SOLID, and during an
   active sketch on SKETCH. These positions follow your annotated screenshot.
   The UI XML is a report, not a configuration file to import into Fusion.

YOUR SCRIPT
The sole configured command is Show Selected Element References, promoted in
both panels and also present in their dropdowns. It launches the existing
script in the exact folder you supplied; no original script is changed.
The included command icons are copies of that script's existing ScriptIcon.svg.

ADD ENTRIES
Edit ENTRIES near the top of SyScriptsPanel.py. Uncomment and fill in either
placeholder dictionary, or duplicate it for more items. Each id must be unique
and use letters, numbers or underscores. Supply the containing folder, not the
.py filename. Scripts and add-ins use the same entry format. These are your
explicit choices; this version does not automatically mirror Created by me.
Only the main entry has promoted=True. Other entries stay in the dropdown;
Fusion uses its default command icon unless an icon folder is specified.
For an intentionally long-running script, add 'wait_for_finish': False.
Stop and start SyScriptsPanel after changing the list.

POSITION
PANELS contains each tab ID, a unique panel ID, and the panel to place it after.
The current anchor is InspectPanel, following your annotated screenshot.
For the literal far-right end of a tab, replace InspectPanel with an empty
string in that tab's PANELS entry.

ADD-IN ENTRIES
Clicking an add-in entry starts that add-in. If already running, a message says
so. It does not invoke a particular tool inside that add-in. To invoke a tool,
its existing command definition ID would need to be configured separately.
Stopping this launcher removes its panels and command definitions; it does not
stop other add-ins that you have launched.

SELECTIONS
The launcher intercepts its own button request and queues the existing script
without starting an empty intermediary command. This is intended to preserve
the selection used by Show Selected Element References. Validate this in Fusion
by selecting a projected curve and clicking the toolbar icon in Sketch mode.

VALIDATION
Python syntax, manifest JSON, SVG XML, and mocked lifecycle/dispatch checks were
checked outside Fusion. Live Fusion UI positioning and selection behavior still
need checking on your installation. Requires Fusion July 2024 or later API.
