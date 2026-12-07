"""KDS unit tests - run with: python -m unittest discover -s tests"""

import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from kds.config import load_config
from kds.models import KnowledgeBase
from kds.pipeline import Pipeline


class TestConfig(unittest.TestCase):
    def test_load_and_validate(self):
        cfg = load_config(ROOT)
        self.assertEqual(cfg.validate(), [])
        self.assertIn("PER", cfg.entity_codes())
        self.assertIn("INHERIT", cfg.relation_codes())


class TestPipeline(unittest.TestCase):
    def test_full_pipeline_on_demo(self):
        data = os.path.join(ROOT, "examples", "design-graphology", "data")
        with tempfile.TemporaryDirectory() as tmp:
            pipe = Pipeline(ROOT)
            kb = pipe.run(
                sources=os.path.join(data, "sources.json"),
                entities=os.path.join(data, "entities.json"),
                relations=os.path.join(data, "relations.json"),
                out_dir=tmp,
            )
            self.assertTrue(os.path.exists(
                os.path.join(tmp, "knowledge_base.json")))
            self.assertTrue(os.path.exists(
                os.path.join(tmp, "analysis.json")))
        self.assertEqual(len(kb.sources), 68)
        self.assertEqual(len(kb.entities), 239)
        # Source data has 425 declared relations; S4 correctly drops one
        # self-loop (P40 "阿尔伯斯 INHERIT 阿尔伯斯"), leaving 424.
        self.assertEqual(len(kb.relations), 424)
        self.assertTrue(any("self-loop" in x for x in kb.report.dropped["link"]))
        self.assertEqual(kb.report.metrics["counts"]["entity_types"]["PER"], 80)

    def test_provenance_gate_drops_orphans(self):
        pipe = Pipeline(ROOT)
        kb = KnowledgeBase()
        with tempfile.TemporaryDirectory() as tmp:
            sf = os.path.join(tmp, "s.json")
            json.dump([{"id": "S1", "title": "T"}], open(sf, "w"))
            ef = os.path.join(tmp, "e.json")
            json.dump([
                {"id": "E1", "label": "有出处", "type": "CON", "sources": ["S1"]},
                {"id": "E2", "label": "无出处", "type": "CON", "sources": ["XX"]},
            ], open(ef, "w"))
            kb = pipe.run(sf, ef, None)
        ids = {e.id for e in kb.entities}
        self.assertIn("E1", ids)
        self.assertNotIn("E2", ids)


if __name__ == "__main__":
    unittest.main(verbosity=2)
