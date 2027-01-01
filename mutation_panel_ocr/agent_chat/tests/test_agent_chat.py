# -*- coding: utf-8 -*-
"""Tests for the nested agent chat tool. No network, no model contact."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
OCR_ROOT = os.path.dirname(PKG)
sys.path.insert(0, OCR_ROOT)
from agent_chat.boxes import BoxRoom, BoxStore, AccessDenied
from agent_chat.chat import GroupChat
from agent_chat.engine import RoomEngine
from agent_chat.identities import Identity, IdentityRegistry
from agent_chat.roles import RoleRegistry, Role
from agent_chat.scenarios.base import load_scenario

CONFIG = os.path.join(PKG, "config")
EXAMPLES = os.path.join(PKG, "examples")
IDS = [
    Identity("M01", "Hunyuan", "model", "hunyuan"),
    Identity("M02", "Doubao", "model", "doubao"),
    Identity("M03", "Zhipu", "model", "hunyuan"),
    Identity("U01", "Alice", "human"),
    Identity("U02", "Bob", "human"),
]


def registry():
    return IdentityRegistry(IDS)


class IdentityTests(unittest.TestCase):
    def test_roster_and_plate_parsing(self):
        r = registry()
        self.assertEqual(len(r.roster()), 5)
        ident, rest = r.parse_tag("[U01 Alice] hello room")
        self.assertEqual(ident.pid, "U01")
        self.assertEqual(rest, "hello room")
        self.assertIsNone(r.parse_tag("[U01 Wrong] hello")[0])
        self.assertIsNone(r.parse_tag("no plate here")[0])

    def test_non_self_model_judgement(self):
        r = registry()
        self.assertEqual(r.judge("M01", "M01").relation, "self")
        self.assertEqual(r.judge("M01", "U01").relation, "human")
        j = r.judge("M01", "M02")
        self.assertEqual(j.relation, "other_model")
        self.assertFalse(j.same_model)
        self.assertEqual(j.author_backend, "doubao")
        self.assertEqual(j.author_tag, "[M02 Doubao]")
        self.assertTrue(r.judge("M01", "M03").same_model)

    def test_capacity_ceiling_and_upgrade(self):
        r = registry()
        cap = r.capacity()
        self.assertEqual(cap["models"], 3)
        self.assertEqual(cap["model_capacity"], 8)
        self.assertEqual(cap["model_default"], 3)
        self.assertEqual(cap["users"], 2)
        self.assertEqual(cap["user_capacity"], 3)
        self.assertEqual(cap["user_default"], 2)
        self.assertTrue(cap["user_upgradeable"])
        # raise users 2 -> 3 (the one allowed upgrade)
        r.add(Identity("U03", "Reviewer", "human"))
        self.assertEqual(r.capacity()["users"], 3)
        self.assertFalse(r.capacity()["user_upgradeable"])
        with self.assertRaises(ValueError):
            r.add(Identity("U04", "Extra", "human"))
        with self.assertRaises(ValueError):
            r.add(Identity("U09", "Extra", "human"))
        # grow models 3 -> 8, ninth refused
        for n in range(4, 9):
            r.add(Identity(f"M{n:02d}", f"Model{n}", "model", f"b{n}"))
        self.assertEqual(r.capacity()["models"], 8)
        with self.assertRaises(ValueError):
            r.add(Identity("M09", "Ninth", "model", "b9"))
        with self.assertRaises(ValueError):
            r.add(Identity("M10", "Tenth", "model", "b10"))

    def test_config_driven_capacity(self):
        r = IdentityRegistry.from_config({
            "model_capacity": 8, "user_capacity": 3, "default_users": 2,
            "identities": [{"pid": "M01", "name": "A", "kind": "model",
                            "backend": "a"},
                           {"pid": "U01", "name": "X", "kind": "human"}]})
        self.assertEqual(r.max_models, 8)
        self.assertEqual(r.max_users, 3)
        self.assertEqual(r.default_users, 2)
        self.assertEqual(r.capacity()["user_slots_free"], 2)
        with self.assertRaises(ValueError):
            IdentityRegistry(max_models=9)
        with self.assertRaises(ValueError):
            IdentityRegistry(max_users=4)

    def test_bad_plate_ids_rejected(self):
        with self.assertRaises(ValueError):
            registry().add(Identity("U09", "X", "model", "x"))
        with self.assertRaises(ValueError):
            registry().add(Identity("M01", "Dup", "model", "x"))
        with self.assertRaises(ValueError):
            registry().add(Identity("M09", "NoBackend", "model"))


class BoxTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.room = self.d.name
        BoxRoom(self.room, registry()).create()

    def tearDown(self):
        self.d.cleanup()

    def test_common_readable_private_restricted(self):
        s = BoxStore(self.room, "M01")
        cfg = s.read_config("common")
        self.assertEqual(cfg["scope"], "common")
        self.assertIn("M01", cfg["readable_by"])
        self.assertEqual(s.read_config("private")["holder"], "M01")
        s.write_private("hand.json", {"cards": ["A", "K"]})
        self.assertEqual(s.read_private("hand.json")["cards"], ["A", "K"])
        with self.assertRaises(AccessDenied):
            s.read_private("hand.json", pid="M02")
        with self.assertRaises(AccessDenied):
            s.write_private("hand.json", {}, pid="U01")
        with self.assertRaises(AccessDenied):
            BoxStore(self.room, "M99")

    def test_public_snapshot_has_no_private_cards(self):
        s = BoxStore(self.room, "M02")
        s.write_private("hand.json", {"secret": "hidden-cards"})
        s.write_public("table.json", {"round": 1})
        blob = json.dumps(s.public_snapshot())
        self.assertIn("round", blob)
        self.assertNotIn("hidden-cards", blob)


class ChatTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        BoxRoom(self.d.name, registry()).create()
        self.chat = GroupChat(self.d.name, registry())

    def tearDown(self):
        self.d.cleanup()

    def test_plate_and_judgement_in_visible_log(self):
        s1 = BoxStore(self.d.name, "M01")
        s2 = BoxStore(self.d.name, "M02")
        m = self.chat.say(s1, "hello", round_no=1)
        self.assertTrue(m.render().startswith("[M01 Hunyuan]"))
        v = self.chat.visible(s2)
        self.assertEqual(len(v), 1)
        self.assertEqual(v[0]["tag"], "[M01 Hunyuan]")
        self.assertEqual(v[0]["judgement"]["relation"], "other_model")
        self.assertEqual(v[0]["judgement"]["author_backend"], "hunyuan")

    def test_private_note_never_reaches_public_log(self):
        s1 = BoxStore(self.d.name, "M01")
        s2 = BoxStore(self.d.name, "M02")
        self.chat.private_note(s1, "my hidden reasoning")
        self.assertEqual(len(self.chat.visible(s2)), 0)
        self.assertIn("hidden reasoning",
                      json.dumps(s1.read_private("notes.json", default=[])))


class RoleTests(unittest.TestCase):
    def setUp(self):
        self.r = RoleRegistry([
            Role("evo", "Evolutionary", "phylogeny", ("tree",),
                 ("phylogen", "lineage"), priority=10),
            Role("struct", "Structural", "spike", ("RBD",),
                 ("spike", "glycosyl"), priority=9),
        ], {"M01": "evo", "M02": "struct", "U01": "evo"})

    def test_trigger_activation_and_silence(self):
        a = self.r.evaluate("M01", "new lineage and phylogeny")
        self.assertTrue(a.activated)
        self.assertEqual(a.matched_triggers, ("phylogen", "lineage"))
        b = self.r.evaluate("M01", "routine check")
        self.assertTrue(b.silent)
        self.assertEqual(b.matched_triggers, ())
        self.assertFalse(self.r.evaluate("M02", "lineage only").activated)

    def test_policies_and_priority(self):
        r = RoleRegistry([
            Role("always", "Always", activation="always"),
            Role("never", "Never", activation="never"),
            Role("mention", "Mention", activation="mention_only"),
        ], {"M01": "always", "M02": "never", "M03": "mention"})
        self.assertTrue(r.evaluate("M01", "").activated)
        self.assertTrue(r.evaluate("M02", "spike").silent)
        self.assertFalse(r.evaluate("M03", "spike").activated)
        self.assertTrue(r.evaluate("M03", "[M03 Zhipu] your turn",
                                   mention_tag="[M03 Zhipu]").activated)
        self.assertEqual(self.r.ordered_pids(["M02", "M01"]), ["M01", "M02"])

    def test_from_config_normalizes_lists(self):
        r = RoleRegistry.from_config({"roles": [
            {"role_id": "x", "label": "X", "triggers": ["abc"],
             "expertise": ["e"]}], "assignments": {"M01": "x"}})
        self.assertEqual(r.get("x").triggers, ("abc",))
        self.assertTrue(r.evaluate("M01", "abc found").activated)


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.room = os.path.join(self.d.name, "room")
        self.e = RoomEngine(CONFIG, self.room)

    def tearDown(self):
        self.d.cleanup()

    def test_validate_initial_config(self):
        v = self.e.validate()
        self.assertTrue(v["ok"], v["errors"])
        self.assertEqual(v["identities"], 5)
        c = v["capacity"]
        self.assertEqual((c["models"], c["users"]), (3, 2))
        self.assertEqual((c["model_capacity"], c["user_capacity"]), (8, 3))
        self.assertEqual((c["model_default"], c["user_default"]), (3, 2))
        self.assertTrue(c["user_upgradeable"])
        self.assertEqual(set(v["backends"]), {"hunyuan", "doubao", "zhipu"})
        for item in json.load(open(os.path.join(CONFIG, "models.json")))["models"]:
            self.assertFalse(item["enabled"])

    def test_no_trigger_everyone_silent(self):
        r = self.e.tick(prompt="routine status check", rounds=2)
        self.assertEqual(r.activated, [])
        self.assertEqual(r.silent, ["M01", "M02", "M03"] * 2)
        s = self.e.status()
        self.assertEqual(s["chat_visible_count"], 0)
        self.assertEqual(s["public_snapshot"]["chat.jsonl"], "")

    def test_domain_triggers_select_specialists_only(self):
        r = self.e.tick(prompt="Spike RBD glycosylation and phylogeny of a lineage",
                        rounds=1)
        self.assertEqual(r.activated, ["M01", "M02"])
        self.assertEqual(r.silent, ["M03"])
        self.assertIn("M01", self.e.status()["public_snapshot"]
                      ["table.json"]["activated"])
        req = BoxStore(self.room, "M01").read_private("pending_request.json")
        self.assertEqual(req["request"]["backend"], "hunyuan")
        self.assertEqual(req["judgement"]["U01"]["relation"], "human")
        self.assertEqual(req["judgement"]["M02"]["relation"], "other_model")
        self.assertIn("phylogenetic", req["role_instructions"])
        self.assertEqual(req["request"]["own_private"]["role"]["label"],
                         "Evolutionary biologist")

    def test_external_reply_is_consumed_and_posted(self):
        s = BoxStore(self.room, "M01")
        s.write_private("pending_reply.json", {
            "action": "analyse_lineage",
            "body": "Phylogenetic placement suggests one introduction.",
            "kind": "action"})
        r = self.e.tick(prompt="phylogeny lineage", rounds=1)
        self.assertEqual(len(r.replies_consumed), 1)
        log = self.e.status()["public_snapshot"]["chat.jsonl"].strip()
        self.assertIn("[M01 Hunyuan]", log)
        self.assertIn("Phylogenetic placement", log)
        self.assertEqual(s.read_private("pending_reply.json"), {})

    def test_judgement_matrix_covers_users_and_models(self):
        m = self.e.judgement_matrix()
        self.assertEqual(set(m), {"M01", "M02", "M03", "U01", "U02"})
        self.assertEqual(m["M02"]["U02"]["relation"], "human")
        self.assertEqual(m["M01"]["M03"]["relation"], "other_model")

    def test_scenario_is_configurable_not_hardcoded(self):
        room = json.load(open(os.path.join(CONFIG, "room.json")))
        self.assertEqual(room["scenario"]["module"], "scenarios.silent_round")
        with self.assertRaises(ImportError):
            load_scenario("scenarios.mahjong", "MahjongScenario",
                          ["agent_chat", "mutation_panel_ocr.agent_chat"])
        for fn in os.listdir(EXAMPLES):
            doc = json.load(open(os.path.join(EXAMPLES, fn)))
            self.assertFalse(doc["implemented"])
            self.assertTrue(doc["template_only"])
        self.assertEqual(len(os.listdir(EXAMPLES)), 4)

    def test_roster_exposes_domains_and_policies(self):
        roster = {x["pid"]: x for x in self.e.roster()}
        self.assertEqual(roster["M01"]["domain"],
                         "phylogenetics and lineage evolution")
        self.assertEqual(roster["M03"]["activation"], "silent_unless_triggered")
        self.assertIsNone(roster["U02"]["role"])
        self.assertNotIn("U03", roster)
        doc = json.load(open(os.path.join(CONFIG, "identities.json")))
        self.assertEqual(doc["default_users"], 2)
        self.assertEqual(doc["upgradeable_to_users"], 3)
        self.assertFalse(doc["upgrade_candidates"][0]["enabled"])


if __name__ == "__main__":
    unittest.main()
