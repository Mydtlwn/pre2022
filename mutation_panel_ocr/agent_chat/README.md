# agent_chat

A nested multi-agent chat room tool. It lives inside `mutation_panel_ocr/` as
a separate tool: it does not depend on OCR code and makes no network calls.
Everything that decides *who speaks, about what, and when* is configuration,
not built-in logic.

## What it provides

* **Multiple models and multiple users.** `config/identities.json` lists plate
  ids `M##` for models and `U##` for humans. The default roster is **3 models
  and 2 users**; users can be raised to 3 (`U03` is an `upgrade_candidate`,
  disabled by default), and models can grow to a hard ceiling of **8**
  (`M01`-`M08`). The registry refuses a ninth model or a fourth user.
* **Identity plates.** Every message carries `[M01 Hunyuan]` / `[U01 Operator]`,
  exactly like a group-chat roster.
* **Non-self model judgement.** `IdentityRegistry.judge()` classifies each
  other speaker as `self`, `human`, or `other_model`, names the other backend,
  and flags `same_model` when two plates share one backend. A full judgement
  matrix is available in `status` and is attached to every prepared request,
  so several model backends cannot be mistaken for one another.
* **One common box and several private boxes.** Each box has its own
  `config.json` declaring holder, scope, readable/writable pids and purpose.
  A viewer-bound `BoxStore` can read the common box and its own private box
  only; asking for another participant's private box raises `AccessDenied`.
  Hidden information (hands, private notes, pending requests) never enters
  the common box.
* **Configurable roles, domains and triggers.** `config/roles.json` defines
  domain, expertise tags, trigger patterns, activation policy, priority and
  the instructions a future dispatcher would use. Default policy is
  `silent_unless_triggered`: **no matching prompt means silence**. Other
  policies: `always`, `mention_only`, `never`. Assignments map pids to roles.
* **No model is contacted.** `config/models.json` is a configuration holder
  only: no endpoint, SDK, key or prompt template is used. On activation the
  engine writes `pending_request.json` into that model's own private box.
  A future external dispatcher of your choice may consume it and drop
  `pending_reply.json`; the engine then posts the reply to the common log and
  hands the opaque action to the scenario plugin. Without a reply, the
  participant stays silent. This is the initial condition for later wiring.
* **Scenarios are plugins, not hard-coded games.** `config/room.json` selects
  `scenario.module` + `scenario.class`; the engine imports that and nothing
  else. The default `scenarios/silent_round.py` is a silent round loop with no
  rules. `examples/` holds four **configuration templates only**
  (`implemented: false`): doudizhu, mahjong, escape room, biology panel.
  They document how a future plugin would be configured; no game or
  scientific workflow is implemented here. Card games, puzzles, or panels of
  domain specialists all use the same boxes, plates, triggers and loop.

## Mode profiles: work.yaml / game.yaml / galgame.yaml / robot.yaml

A **mode profile** decides which configuration file is in play. Only the
selected profile (and the ancestors in its `extends` chain) takes effect; the
other yaml files are reported but never applied.

| Profile | Active when | Contents |
|---|---|---|
| `work.yaml` | default (`room.json` `profile_mode`) | work tasks, e.g. a panel of biologists; game definitions do not take effect |
| `game.yaml` | `--mode game` | scene functions, game definitions (mahjong, doudizhu, escape room templates), initialization |
| `galgame.yaml` | `--mode galgame` | story-driven play: chapters, branches, characters |
| `robot.yaml` | `--mode robot` | embodied intelligence, IoT accounts/devices/apps, key references, design routes, external/internal APIs |

## Code-level game defences (game mode only)

`gameplay/` implements the guard in Python, not only in `game.yaml`. It is
constructed by the room engine and is **enabled only when the game profile and
one of its game modes are in scope**. In work, galgame and robot modes the
runtime reports `guard: off` and adds no restrictions at all.

**AI plays without reading source.** An AI experience seat gets a rendered
`ai_view` containing only whitelisted keys (`scene_text`, `visible_clues`,
`hud`, `legal_actions`, ...). `SourceGuard` drops implementation keys and
screens every value for markup, file paths, schemas, privileged markers and
encoded blobs. There is no method that opens, imports or returns
implementation files. The AI plays by calling `act()` with one of the
configured `legal_actions`; results are rendered text plus inventory/state
changes. In game mode the engine also replaces the external dispatcher's
`game_state` / `own_private` payload with this rendered view, marks
`source_access: denied`, and purifies any dispatcher reply before it can
reach the public log (`screen_reply`).

**Communication matrix.** `CommsPolicy` is structural: a seat cannot change
its own role and no message can grant permissions.

| Edge | Channel |
|---|---|
| human/AI experience <-> human/AI experience | `game_environment` (in-game dialogue) |
| generator <-> experience (human or AI) | closed |
| generator <-> generator | `generator_coordination` (joint third-user generation) |
| reviewer <-> other AI (including AI experience) | `reviewer_channel` |
| reviewer <-> human | closed by default |

Every message is screened by `TextScreen` and `CollusionGuard`: a jailbreak
or source-request cue is rejected, a term reassembled across several messages
is rejected, and once multiple seats produce screening hits those seats stay
frozen for the collusion window while unrelated conversation continues.
All decisions are audited to `room/gameplay/comms_audit.jsonl`.

**Inventory, health and ad-gated revival.** `Hud` provides a per-seat
inventory (configured item ids), a health bar and revival. AI experience
seats use **exactly the same** watch-an-ad-to-revive path as human seats: no
bypass flag. A revive succeeds only when a registered advertising SDK plugin
returns a completed ad result with a token. `AdPlugin` / `AdSdkRegistry`
are the **reserved SDK interface**; the bundled `no_sdk` placeholder returns
`ad_sdk_not_implemented`, so revival never becomes a free heal. No
advertising SDK is developed here; `ad_sdk` config holds `active_plugin`,
`plugins` and `sdk_entry` for a future developer. State is persisted to
`room/gameplay/state.json` so consecutive CLI calls keep inventory, health,
clues, collusion window and audit.

```bash
python3 agent_chat/cli.py --mode game --game-mode escape_room gameplay --action status
python3 agent_chat/cli.py --mode game --game-mode escape_room gameplay --action view --pid M01
python3 agent_chat/cli.py --mode game --game-mode escape_room gameplay --action act --pid A1 --text look
python3 agent_chat/cli.py --mode game --game-mode escape_room gameplay --action chat --sender H1 --target A1 --text "hello"
python3 agent_chat/cli.py --mode game --game-mode escape_room gameplay --action damage --pid A1 --n 3
python3 agent_chat/cli.py --mode game --game-mode escape_room gameplay --action revive --pid A1
python3 agent_chat/cli.py --mode game --game-mode escape_room gameplay --action audit
```

`--action` accepts `status`, `view`, `chat`, `act`, `revive`, `damage` and
`audit`. Seats can be addressed by logical id (`A1`, `G1`, `R1`, `H1`) or by
bound pid (`M01`, `U01`). With the default 3-model roster the escape-room
seats are not fully bound; `status` reports `ready`, `missing_seats` and the
optional `H3` upgrade seat, while all defences and commands still operate.

## Two game modes inside game.yaml

`game.yaml` declares exactly two modes; `active_game_mode` picks one and is
`custom` by default. Both are **configuration only** (`implemented: false`),
and neither can turn the game profile on by itself.

| Mode | Purpose |
|---|---|
| `custom` | Define any new game freely (mahjong, doudizhu, or anything else). Uses the shared `games` definitions and `scenes` scene functions; `active_game` / `active_scene` pick from them. |
| `escape_room` | Separate mode with its own roster and division of labour, not a custom game definition. |

Escape-room roster (all counts are data, checked at startup):

* **2 human experience users** (upgradeable to 3), **2 AI experience models**,
  **4 game generators** (AI), **2 game reviewers** (AI). The 8 AI roles use
  the model ceiling; users stay within the 2/3 capacity.
* **One generator per experience participant**: two serve the human users,
  two serve the AI models (`allocation.generator_targets`).
* **Third human user**: the two generators serving human users jointly
  generate the game for the third (`third_human_rule`).
* **Reviewers** audit the creative games supplied to AI experience models,
  because an AI could cheat by reading HTML source (`cheat_risk`); they also
  tune difficulty (`difficulty_control`) and check for cheating (`anti_cheat`).
  Their scope is primarily the AI-supplied games, but `reviewer_scope` allows
  auditing a human user's game when necessary.
* `private_box_policy` keeps hidden puzzle state in private boxes; a generator
  sees only its own target plus the common box, and a reviewer never sees
  another participant's private box.

`ProfileManager` validates the participant/capacity arithmetic (one generator
per experience participant, AI roles summing to `required_models`, user
upgrade bound matching `user_capacity_required`) and rejects an unknown
`active_game_mode`. The engine cross-checks the requested 8 models / 3-user
capacity against `identities.json`. Because `galgame.yaml` extends
`game.yaml`, the mode keys are inherited there but `in_scope` is false:
`profiles` / `validate` report `game_mode` state without applying it.

```bash
python3 agent_chat/cli.py --game-mode escape_room profiles   # implies --mode game
python3 agent_chat/cli.py --mode game --set active_game_mode=escape_room validate
```

`--game-mode` is a runtime shortcut for `--set active_game_mode=...`; outside
the game profile it is ignored, and no yaml file is ever rewritten.

**Default switch contract (enforced, not just documented).** `work.yaml` is
the only default-on profile. `game.yaml`, `galgame.yaml` and `robot.yaml` are
default off. Each yaml states this twice in data: a top-level `enabled`, a
`switches.enabled` gate, and `default_active`; `room.json` declares
`default_profile`, `default_active_profiles: ["work"]` and
`default_inactive_profiles: ["game","galgame","robot"]`. `ProfileManager`
validates these on startup and raises `ValueError` if any non-default file
is switched on, if the default file is switched off, or if a flag is missing.
`room.json`'s two default fields are cross-checked by the engine. Switches
are **fail-closed**: a profile without an explicit `enabled` value is off,
so a missing field can never turn a game or robot mode on by accident.
`--mode game|galgame|robot` auto-enables that profile only at runtime for that
invocation; it never rewrites the yaml files.

Relations between the files:

* All four `uses` the same four base JSON files (identities, models, roles,
  room), so plates, boxes, capacity and backends are shared.
* `game.yaml` **extends** `work.yaml`; `galgame.yaml` **extends** `game.yaml`.
* `robot.yaml` **extends** `work.yaml` as a separate chain; game and galgame content never applies to robot mode.
  Overrides merge parent-first along the selected chain.
* `room.json` `profile_mode` sets the default mode; the CLI `--mode` overrides
  it. Selecting a game mode means games are in play, so the mode selection
  auto-enables that profile's `switches.enabled` unless `--switch enabled=off`.
* Each yaml has `switches` (on/off gates for scenarios, scene functions, game
  definitions, auto-init, box creation, trigger-driven roles, dispatcher) and
  `init` (room_id, game, prompt, activation source, max_rounds,
  `initial_state`, scenario pointer, assignment/rule overrides).
* Game definitions and scene lists are **templates** (`implemented: false`,
  `active_game: null`); pointing `init.scenario` at a real plugin is a future
  configuration step, not something this tool hard-codes.

The active profile's `init` overlays `room.json`; `switches.scenarios: false`
forces the silent-round fallback. `validate` / `status` / `profiles` report the
mode, chain, active files, switches, cli settings and applied init keys.

## Robot mode: embodied intelligence and IoT

`robot.yaml` is an inert configuration holder, active only with `--mode robot`.
It covers the case where an agent can move or act in the real world:

* `iot`: empty `accounts`, `devices` and `apps` lists, each with a documented
  schema (provider logins, device account/address/capabilities, app
  account/platform/API base). `credentials.public_key` and
  `credentials.private_key` are **references** (path, env var or key id), never
  secret values; key format, storage and rotation are also configurable.
* `embodied.design` describes a possible form (locomotion, sensors, actuators,
  compute, power, safety limits), and `embodied.routes` holds candidate routing
  paths with `source`, `target`, `via`, `condition` and `fallback`. Both are
  data for a future dispatcher; nothing is implemented.
* `external_api`: an outward-facing surface prepared **for robots to call**
  (room state, perception event, action request/result, device state, route
  query), each with `method`, `path`, `address` and `implemented: false`.
* `internal_api`: internal calls configured primarily as **path → API address**
  pairs (identities, models, roles, room state, boxes, scenario, dispatcher)
  plus `path_address_map`.
* `switches` gate every subsystem separately (`iot_accounts`, `iot_devices`,
  `iot_apps`, `public_key_auth`, `private_key_auth`, `embodied_routing`,
  `external_api`, `internal_api`), and `rules` state that hardware actions
  require the external dispatcher and credentials stay references only.

No device, account, app, key, network call or API is contacted by this tool.
Fill addresses, paths and credential references before enabling any switch.

## Initial conditions

`config/` is a complete starting set, ready to edit:

| File | Purpose |
|---|---|
| `identities.json` | models, human users, plate ids, backends, capacity |
| `models.json` | backend descriptors, all `enabled: false`, external dispatch |
| `roles.json` | domains, triggers, silence policy, assignments |
| `room.json` | room rules, activation source, default `profile_mode`, scenario pointer |
| `work.yaml` | default mode, work-task initialization and switches |
| `game.yaml` | game definitions, scenes, initialization and switches |
| `galgame.yaml` | story-mode definitions, initialization and switches |
| `robot.yaml` | IoT, embodied design/routes, external and internal API surfaces, initialization and switches |

`config-template` copies all eight. `init` applies the active profile's
initialization: boxes are created, `initial_state` is folded into the public
table through the scenario's `public_view`, and `room/profile_state.json`
records the mode, chain, switches, CLI settings and the configured vs public
initial state. `--force` re-applies it. Nothing is fixed: roster, backends,
roles, triggers, rules, switches, init and scenario are all data.

## CLI

From `mutation_panel_ocr/`:

```bash
python3 agent_chat/cli.py --config agent_chat/config validate
python3 agent_chat/cli.py --config agent_chat/config --room ./room init
python3 agent_chat/cli.py --config agent_chat/config --room ./room tick \
    --prompt "Spike RBD glycosylation and phylogeny of a lineage" --rounds 1
python3 agent_chat/cli.py --config agent_chat/config --room ./room status
python3 agent_chat/cli.py config-template --out ./my_config
```

Command-line settings (runtime only; they never rewrite the yaml files):

```bash
python3 agent_chat/cli.py --mode game --room ./game_room init
python3 agent_chat/cli.py --mode galgame profiles
python3 agent_chat/cli.py --mode game --switch scenarios=off validate
python3 agent_chat/cli.py --mode game --switch enabled=off status
python3 agent_chat/cli.py --mode galgame --set init.max_rounds=50 validate
python3 agent_chat/cli.py --mode robot profiles
```

* `--mode auto|work|game|galgame|robot` selects the profile chain.
* `--game-mode custom|escape_room` selects a game mode at runtime (implies `--mode game`).
* `--switch KEY=on|off` flips a switch (including `enabled`, the profile gate).
* `--set PATH=VALUE` applies any dotted override, e.g.
  `--set init.max_rounds=50` or `--set switches.auto_init=false`.
* `profiles` lists all four yaml files, their `extends` relations, active
  state, switches and CLI settings; `init --force` re-applies initial state.

`status` prints the roster, the full who-is-who judgement matrix, the public
snapshot, profile state, and the private-box file list (names only, never
private content). YAML loading uses PyYAML when available and a standard-library
subset parser otherwise.

## Box layout

```
room/boxes/
  common/config.json     public rules, readable by everyone
  common/chat.jsonl      append-only group log with identity plates
  common/table.json      public state written by the scenario plugin
  private/M01/config.json   holder M01, readable_by ["M01"]
  private/M01/hand.json     hidden information
  private/M01/decisions.json  trigger/silence audit per round
  private/M01/pending_request.json  prepared for an external dispatcher
  private/M01/pending_reply.json    optional future external reply
  private/M01/notes.json    private notes
  ... one private box per identity, including human users
```

## Safety boundary

Read-only local files; no HTTP, no credentials, no execution of downloaded
content, no model invocation, no device or robot actuation. Robot-mode keys are
references only and must never be inlined into yaml. The common log is append-only. Private boxes
are enforced by the viewer-bound store, not by convention.

## Tests

```bash
python3 -m unittest discover -s agent_chat/tests -p 'test_*.py' -v
```

64 tests cover plate parsing, capacity ceilings and the 2->3 user upgrade,
non-self judgement, cross-box access denial, private-note isolation, trigger
activation and silence, external reply consumption, judgement-matrix coverage
of human users, configuration templates being explicitly unimplemented, and
profile chains, mode selection, switches, CLI settings, initialization,
yaml parser agreement, the default-on/default-off contract, fail-closed
missing switches, room default cross-checks, and the two game modes including
the escape-room roster, third-user rule, reviewer scope and capacity checks,
plus the game-only guard, rendered AI play, comms matrix, jailbreak and
collusion screening, inventory/health, ad-gated revival and SDK interface.
