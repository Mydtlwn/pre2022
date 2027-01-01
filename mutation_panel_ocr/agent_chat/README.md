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

## Initial conditions

`config/` is a complete starting set, ready to edit:

| File | Purpose |
|---|---|
| `identities.json` | models, human users, plate ids, backends, capacity |
| `models.json` | backend descriptors, all `enabled: false`, external dispatch |
| `roles.json` | domains, triggers, silence policy, assignments |
| `room.json` | room rules, activation source, scenario plugin pointer |

Copy them with `config-template` and edit freely. Nothing is fixed: roster,
backends, roles, triggers, rules and scenario are all data.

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

`status` prints the roster, the full who-is-who judgement matrix, the public
snapshot, and the private-box file list (names only, never private content).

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
content, no model invocation. The common log is append-only. Private boxes
are enforced by the viewer-bound store, not by convention.

## Tests

```bash
python3 -m unittest discover -s agent_chat/tests -p 'test_*.py' -v
```

19 tests cover plate parsing, capacity ceilings and the 2->3 user upgrade,, non-self judgement, cross-box access denial,
private-note isolation, trigger activation and silence, external reply
consumption, judgement-matrix coverage of human users, and configuration
templates being explicitly unimplemented.
