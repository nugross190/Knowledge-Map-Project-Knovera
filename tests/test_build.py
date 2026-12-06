"""Tests for scripts/build.py. Run: python -m unittest discover -s tests

The tests never write into the repository: builds go to temporary folders.
"""
import functools
import importlib.util
import json
import re
import sys
import tempfile
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build  # noqa: E402
import check_generated  # noqa: E402

ROOT = build.ROOT


@functools.lru_cache(maxsize=None)
def site():
    """The repository's data, loaded once. Tests that change it work on a copy (json round trip)."""
    return build.load_site()


def copy(value):
    return json.loads(json.dumps(value))


def payload(page, name):
    """The JSON a page carries in `const <name> = ...;`, decoded."""
    return json.loads(page.split(f"const {name} = ")[1].split(";\n")[0].replace("<\\/", "</"))


def row(**kw):
    base = {"id": "SNI-01-900", "simpul": "SNI-01", "tingkat": "1", "soal": "Soal uji?", "jawaban": "Jawaban", "catatan": ""}
    base.update(kw)
    return base


class ValidateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.topics, cls.rows = site().topics, site().rows

    def errors(self, *extra):
        return build.validate(self.topics, self.rows + list(extra))

    def test_bank_is_valid(self):
        self.assertEqual(build.validate(self.topics, self.rows), [])

    def test_every_topic_has_questions(self):
        used = {r["simpul"] for r in self.rows}
        for d in self.topics["domains"]:
            for code in d["topics"]:
                self.assertIn(code, used, f"{code} has no questions")

    def test_weights_sum_to_100(self):
        self.assertEqual(sum(d["weight"] for d in self.topics["domains"]), 100)

    def test_rejects_duplicate_id(self):
        self.assertTrue(any("duplicate id" in e for e in self.errors(row(id=self.rows[0]["id"], soal="Lain?"))))

    def test_rejects_unknown_topic(self):
        self.assertTrue(any("unknown simpul" in e for e in self.errors(row(id="XXX-01-001", simpul="XXX-01"))))

    def test_rejects_id_outside_its_topic(self):
        self.assertTrue(any("must start with" in e for e in self.errors(row(id="SNI-02-900"))))

    def test_rejects_bad_level(self):
        self.assertTrue(any("tingkat" in e for e in self.errors(row(tingkat="4"))))

    def test_rejects_empty_answer(self):
        self.assertTrue(any("required" in e for e in self.errors(row(jawaban=""))))

    def test_rejects_repeated_question(self):
        self.assertTrue(any("same question" in e for e in self.errors(row(soal=self.rows[0]["soal"].upper()))))

    def test_whole_site_is_valid(self):
        self.assertEqual(build.validate_site(site()), [])


class PagesTest(unittest.TestCase):
    """Cross-page links: file names in docs/, URLs in the hosted claude.ai copies."""

    @classmethod
    def setUpClass(cls):
        cls.local = build.render_site(site(), {})
        cls.links = build.hosted_links(site())
        cls.hosted = build.render_site(site(), cls.links)

    def test_every_hosted_page_is_built(self):
        self.assertTrue(set(build.ARTIFACT_URLS) <= set(self.local), "every hosted page must also be built locally")
        self.assertEqual(set(self.links), set(build.page_names(site())))
        self.assertTrue(set(self.local) <= set(self.links), "every built page needs a hosted link")

    def test_local_pages_link_by_file_name(self):
        for name, body in self.local.items():
            self.assertNotIn("/*__DATA__*/", body, name)
            self.assertNotIn(build.PAGES_URL, body, f"{name} links to the hosted site instead of a local file")
            for url in build.ARTIFACT_URLS.values():
                self.assertNotIn(url, body, f"{name} links to a hosted copy instead of a local file")

    def test_hosted_pages_link_by_url(self):
        self.assertIn(build.ARTIFACT_URLS["peta.html"], self.hosted["bank.html"])
        self.assertIn(build.ARTIFACT_URLS["bank.html"], self.hosted["peta.html"])
        self.assertIn(f'href="{build.PAGES_URL}"', self.hosted["peta-fisika.html"])
        # A page without a hosted copy is reached on GitHub Pages, in attributes and in the page data alike.
        self.assertEqual(payload(self.hosted["peta-fisika.html"], "MAP")["bank"], build.PAGES_URL + "bank-fisika.html")
        names = "|".join(re.escape(n) for n in self.links)
        for name in build.ARTIFACT_URLS:
            self.assertIsNone(re.search(f'href="({names})', self.hosted[name]), f"{name} keeps a relative link")

    def test_pages_url_and_site_base_agree(self):
        self.assertTrue(build.PAGES_URL.startswith("https://") and build.PAGES_URL.endswith("/"))
        self.assertTrue(build.PAGES_URL.endswith(build.SITE_BASE))
        self.assertTrue(build.SITE_BASE.startswith("/") and build.SITE_BASE.endswith("/"))

    def test_templates_are_assembled(self):
        for name, body in self.local.items():
            self.assertNotIn("/*@include", body, name)
            self.assertNotIn("__TITLE__", body, name)
            self.assertEqual(body.count("Shared light theme"), 1, name)
            self.assertNotIn("prefers-color-scheme: dark", body, name)
            self.assertLess(body.index("Shared light theme"), body.index("</style>"), name)

    def test_script_json_cannot_end_the_script(self):
        text = "a </script> b <!-- c -->"
        out = build.script_json({"t": text})
        self.assertNotIn("</", out)
        self.assertNotIn("<!--", out)
        self.assertEqual(json.loads(out.replace("<\\/", "</")), {"t": text})


class BuildTest(unittest.TestCase):
    """The build into a folder: complete, repeatable, and tidy about files it no longer makes."""

    def test_build_writes_the_site(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            build.build(site(), out)
            self.assertTrue((out / ".nojekyll").exists(), "docs/.nojekyll stops Jekyll from processing the site")
            self.assertEqual(sorted(p.name for p in out.iterdir() if p.name != ".nojekyll"),
                             sorted(build.page_names(site()) + ["questions.json"]))
            page = (out / "404.html").read_text(encoding="utf-8")
            self.assertNotIn("__SITE_BASE__", page)
            self.assertIn(f'href="{build.SITE_BASE}"', page)
            for p in out.glob("*.html"):
                self.assertTrue(p.read_text(encoding="utf-8").startswith(build.HEAD), p.name)

    def test_second_build_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            first = build.build(site(), out)[out]
            self.assertTrue(first[0])
            self.assertEqual(build.build(site(), out)[out], ([], []))

    def test_files_no_longer_built_are_removed(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            build.build(site(), out)
            (out / "peta-dihapus.html").write_text("old page", encoding="utf-8")
            (out / "CNAME").write_text("example.org", encoding="utf-8")
            changed, removed = build.build(site(), out)[out]
            self.assertEqual((changed, removed), ([], ["peta-dihapus.html"]))
            self.assertTrue((out / "CNAME").exists(), "files the build does not make are left alone")

    def test_artifact_fragments(self):
        with tempfile.TemporaryDirectory() as d:
            docs, frags = Path(d) / "docs", Path(d) / "build"
            build.build(site(), docs, frags)
            self.assertEqual(sorted(p.name for p in frags.iterdir()),
                             sorted(n.replace(".html", ".fragment.html") for n in build.ARTIFACT_URLS))
            body = (frags / "peta-fisika.fragment.html").read_text(encoding="utf-8")
            self.assertFalse(body.startswith("<!doctype"), "a fragment is the page body only")

    def test_committed_docs_are_up_to_date(self):
        """docs/ in the repository is what the build makes now (CI checks the same after rebuilding)."""
        expected = build.site_files(site())
        docs = ROOT / "docs"
        on_disk = {p.name for p in docs.iterdir() if p.is_file()}
        self.assertEqual(on_disk, set(expected), "run python scripts/build.py")
        for name, content in expected.items():
            data = content.encode("utf-8") if isinstance(content, str) else content
            self.assertEqual((docs / name).read_bytes(), data, f"docs/{name} is out of date: run python scripts/build.py")


class SubjectBanksTest(unittest.TestCase):
    """data/questions/<map id>.csv (specs/question-spec.md)."""

    @classmethod
    def setUpClass(cls):
        cls.banks, cls.maps = site().banks, site().maps

    def test_banks_are_valid(self):
        self.assertTrue(self.banks, "data/questions/ has no banks")
        self.assertEqual(build.validate_subject_banks(self.banks, self.maps), [])

    def test_konteks_share(self):
        for name, rows in self.banks.items():
            share = sum(bool(r["konteks"]) for r in rows) / len(rows)
            self.assertGreaterEqual(share, build.MIN_KONTEKS_SHARE, f"{name}: konteks is {share:.0%}")

    def test_level1_share(self):
        for name, rows in self.banks.items():
            share = sum(r["tingkat"] == "1" for r in rows) / len(rows)
            self.assertGreaterEqual(share, build.MIN_LEVEL1_SHARE, f"{name}: level 1 is {share:.0%}")

    def test_every_topic_has_enough_questions(self):
        for name, rows in self.banks.items():
            per_topic = Counter(r["simpul"] for r in rows)
            for d in self.maps[name]["domains"]:
                for t in d["topics"]:
                    self.assertGreaterEqual(per_topic[t["code"]], build.MIN_PER_TOPIC, f"{name}: {t['code']}")

    def test_rejects_bank_without_map(self):
        rows = next(iter(self.banks.values()))[:1]
        self.assertTrue(any("no map" in e for e in build.validate_subject_banks({"tidak-ada": rows}, self.maps)))

    def test_rejects_empty_bank(self):
        """A header-only CSV is an error, not a division by zero in the report."""
        name = next(iter(self.banks))
        self.assertTrue(any("no questions" in e for e in build.validate_subject_banks({name: []}, self.maps)))

    def test_rejects_unknown_topic(self):
        name, rows = next(iter(self.banks.items()))
        bad = dict(rows[0], id="XXX-01-001", simpul="XXX-01")
        self.assertTrue(any("unknown simpul" in e for e in build.validate_subject_banks({name: rows + [bad]}, self.maps)))

    def test_konteks_items_are_marked_and_html_free(self):
        for name, rows in self.banks.items():
            self.assertTrue(any(r["konteks"] for r in rows), f"{name} has no konteks items")
            for r in rows:
                self.assertNotRegex(r["soal"] + r["jawaban"] + r["catatan"], r"<[a-z/]", f"{name} {r['id']}: the bank page shows text, not HTML")

    def test_bank_pages_are_built_and_linked(self):
        pages = build.bank_pages(self.banks, self.maps, {})
        map_pages = build.map_pages(self.maps, {}, self.banks)
        for name in self.banks:
            body = pages[f"bank-{name}.html"]
            self.assertNotIn("/*__DATA__*/", body)
            data = payload(body, "DATA")
            self.assertEqual(data["bank"]["key"], f"bank-soal-{name}-v1")
            self.assertEqual(data["topics"]["map_url"], f"peta-{name}.html")
            self.assertEqual(payload(map_pages[f"peta-{name}.html"], "MAP")["bank"], f"bank-{name}.html")

    def test_bank_pages_have_swipe_mode(self):
        pages = {**build.bank_pages(self.banks, self.maps, {}),
                 "bank.html": build.pages(site().topics, build.question_json(site().rows), {})["bank.html"]}
        for name, page in pages.items():
            for needle in ('id="feedOpen"', '<dialog class="feed" id="feed"', "function makeFeed", 'get("mode") === "geser"',
                           "function storyGrade"):
                self.assertIn(needle, page, name)
        self.assertIn("MAP.bank + '?mode=geser\"", build.map_pages(self.maps, {})["peta-fisika.html"])


class MapsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = site().maps

    def test_there_is_at_least_one_map(self):
        self.assertIn("fisika", self.maps)

    def test_maps_are_valid(self):
        for name, m in self.maps.items():
            self.assertEqual(build.validate_map(name, m), [], name)

    def test_validator_catches_problems(self):
        m = copy(self.maps["fisika"])
        first = m["domains"][0]["topics"][0]
        m["domains"][0]["topics"].append(dict(first))            # duplicate code
        m["domains"][1]["topics"][0]["code"] = "XXX-01"          # wrong domain prefix
        m["domains"][1]["topics"][1]["tier"] = 5                 # bad tier
        m["path"].append({"title": "x", "to": "NOPE-01"})        # dangling path step
        errors = " | ".join(build.validate_map("fisika", m))
        for needle in ("duplicate code", "must start with", "tier must be", "unknown code"):
            self.assertIn(needle, errors)

    def test_maps_follow_soft_rules(self):
        for name, m in self.maps.items():
            self.assertEqual(build.lint_map(name, m), [], name)

    def test_lint_catches_problems(self):
        m = copy(self.maps["fisika"])
        t = m["domains"][0]["topics"][0]
        t["sum"] = "kata " * 40
        t["traps"] = []
        t["blocks"][0]["li"] = ["<b>a</b> dan <b>b</b>"]
        for d in m["domains"]:
            for topic in d["topics"]:
                topic["tier"] = 1
        warnings = " | ".join(build.lint_map("fisika", m))
        for needle in ("summary has", "no traps", "more than one bold", "tier mix"):
            self.assertIn(needle, warnings)

    def test_lanjut_tag(self):
        m = copy(self.maps["fisika"])
        m["domains"][0]["topics"][0]["lanjut"] = "ya"
        self.assertIn("'lanjut' must be true or false", " | ".join(build.validate_map("fisika", m)))
        m["domains"][0]["topics"][0]["lanjut"] = True
        self.assertEqual(build.validate_map("fisika", m), [])
        self.assertIn("no 'lanjut_note'", " | ".join(build.lint_map("fisika", m)))
        tagged = {name for name, mp in self.maps.items() if any(t.get("lanjut") for d in mp["domains"] for t in d["topics"])}
        self.assertTrue({"matematika", "bahasa-indonesia", "bahasa-inggris", "sejarah"} <= tagged, tagged)
        page = build.map_pages(self.maps, {})["peta-matematika.html"]
        self.assertIn('id="onlyLanjut"', page)
        self.assertIn('"lanjut": true', page)

    def test_grades_come_from_src(self):
        m = copy(self.maps["fisika"])
        m["domains"][0]["topics"][0]["src"] = "Kelas 10"
        self.assertIn("src 'Kelas 10' must be one of", " | ".join(build.validate_map("fisika", m)))
        self.assertEqual(build.GRADE_LABELS["Kelas XI–XII"], ["XI", "XII"])
        self.assertEqual(build.GRADE_LABELS["Semua kelas"], ["X", "XI", "XII"])
        page = build.map_pages(self.maps, {})["peta-fisika.html"]
        data = payload(page, "MAP")
        for t in (t for d in data["domains"] for t in d["topics"]):
            self.assertEqual(t["grades"], build.GRADE_LABELS[t["src"]], t["code"])
        self.assertTrue(data["icon"])
        self.assertIn('id="grades"', page)

    def test_map_pages_have_story_mode(self):
        for name, page in build.map_pages(self.maps, {}).items():
            for needle in ('id="feedOpen"', '<dialog class="feed" id="feed"', "function makeFeed", 'params.get("mode") === "geser"'):
                self.assertIn(needle, page, name)

    def test_every_map_has_an_icon(self):
        icons = build.load_icons()
        for name in self.maps:
            self.assertIn(name, icons)

    def test_map_pages_render(self):
        pages = build.map_pages(self.maps, {})
        for m in self.maps.values():
            body = pages[f"peta-{m['id']}.html"]
            self.assertNotIn("/*__MAP__*/", body)
            self.assertNotIn("__TITLE__", body)
            self.assertIn(f"<title>{m['title']}</title>", body)


class SubjectsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subjects, cls.maps, cls.tka, cls.groups = site().subjects, site().maps, site().tka, site().groups

    def test_roster_is_valid_and_complete(self):
        self.assertEqual(build.validate_subjects(self.subjects, self.maps, self.tka, self.groups), [])

    def test_validator_catches_problems(self):
        subjects = copy(self.subjects)
        subjects.append(dict(subjects[0]))                                   # duplicate id
        subjects[1] = dict(subjects[1], tka=["tka-tidak-ada"])               # unknown TKA bank
        subjects = [s for s in subjects if s.get("map") != "fisika"]         # fisika map left out
        errors = " | ".join(build.validate_subjects(subjects, self.maps, self.tka, self.groups))
        for needle in ("duplicate id", "unknown TKA bank", "map fisika is not listed", "tka-fisika-pilihan-2025 is not listed"):
            self.assertIn(needle, errors)

    def test_validator_checks_groups(self):
        subjects = copy(self.subjects)
        subjects[0]["group"] = "olahraga"
        subjects[1]["also"] = ["ips", "seni"]
        subjects[2].pop("short")
        lanjut = next(s for s in subjects if s.get("lanjut_of"))
        lanjut["group"] = "umum"
        errors = " | ".join(build.validate_subjects(subjects, self.maps, self.tka, self.groups))
        for needle in ("group must be one of", "bad extra group seni", "needs 'short'", "belongs in group 'lanjut'"):
            self.assertIn(needle, errors)

    def test_status_reports_every_subject(self):
        lines = build.subject_status(self.subjects, self.maps, site().banks, self.tka)
        self.assertEqual(len(lines), len(self.subjects) + 1)
        text = "\n".join(lines)
        self.assertIn("tag di peta matematika", text)
        self.assertIn("bank", text)


class CpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cp, cls.subjects = site().cp, site().subjects

    def test_cp_files_are_valid(self):
        self.assertLessEqual({"bahasa-indonesia", "matematika"}, set(self.cp))
        for name, doc in self.cp.items():
            self.assertEqual(build.validate_cp(name, doc, self.subjects), [], name)

    def test_cp_covers_every_fase(self):
        ids = {c["id"] for doc in self.cp.values() for c in doc["capaian"]}
        for fase in build.CP_FASES:
            self.assertIn(f"BIN.{fase}.BAC", ids)                       # reading, the literacy domain
            for code in ("BIL", "ALJ", "GEO", "DAT"):
                self.assertIn(f"MAT.{fase}.{code}", ids)
        self.assertNotIn("MAT.E.UKR", ids)                               # Pengukuran ends at Fase D in CP 2025

    def test_validator_catches_problems(self):
        doc = copy(self.cp["matematika"])
        doc["capaian"].append(copy(doc["capaian"][0]))                   # MAT.A.BIL twice
        doc["capaian"][1]["id"] = "MAT.A.XYZ"                            # id that does not match fase and elemen
        doc["capaian"][2]["butir"][1]["id"] = "MAT.A.UKR.9"              # gap in butir numbers
        doc["capaian"][3].update(id="MAT.A.PNL", elemen="PNL")           # a process element as capaian
        doc["capaian"][4]["butir"][0]["teks"] = "teks yang tidak ada"    # butir not copied from the capaian
        doc["capaian"] = [c for c in doc["capaian"] if c["fase"] != "F"]
        errors = " | ".join(build.validate_cp("matematika", doc, self.subjects))
        for needle in ("duplicate capaian MAT.A.BIL", "MAT.A.XYZ must have id", "butir 2 must have id MAT.A.UKR.2",
                       "PNL is not a content element", "butir text must be copied", "fase F has no capaian"):
            self.assertIn(needle, errors)
        other = " | ".join(build.validate_cp("kimia-baru", copy(self.cp["matematika"]), self.subjects))
        self.assertIn("id must be the file name", other)
        self.assertIn("kimia-baru is not a subject", other)


class TkaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.banks = site().tka

    def test_banks_are_valid(self):
        self.assertTrue(self.banks, "data/tka/ has no banks")
        for name, b in self.banks.items():
            self.assertEqual(build.validate_tka(name, b), [], name)

    def test_validator_catches_problems(self):
        name, b = next(iter(self.banks.items()))
        b = copy(b)
        items = {it["format"]: it for it in b["soal"]}
        b["id"] = "lain"                                          # id differs from file name
        b["soal"].append(dict(b["soal"][0]))                      # duplicate id
        items["pilihan-ganda"]["kunci"] = 9                       # key outside the options
        items["pilihan-ganda"]["passage"] = "NOPE"                # unknown passage
        items["pilihan-ganda"]["soal"] += " [Gambar]"
        items["pilihan-ganda"].pop("gambar", None)                # marker without a description
        items["benar-salah"]["kunci"] = [True]                    # wrong length
        items["benar-salah"].pop("kolom")
        items["pilihan-ganda-kompleks"]["kunci"] = [3, 1]         # not sorted
        items["pilihan-ganda-kompleks"]["keyakinan_kunci"] = "pasti"
        errors = " | ".join(build.validate_tka(name, b))
        for needle in ("must match the file name", "duplicate id", "index of one option", "unknown teks",
                       "no 'gambar'", "one true/false", "needs 'kolom'", "sorted list", "keyakinan_kunci"):
            self.assertIn(needle, errors)

    def test_missing_key_needs_tidak_ada(self):
        name, b = next(iter(self.banks.items()))
        b = copy(b)
        b["soal"][0]["kunci"] = None
        b["soal"][0]["keyakinan_kunci"] = "tinggi"
        self.assertTrue(any("tidak ada" in e for e in build.validate_tka(name, b)))
        b["soal"][0]["keyakinan_kunci"] = "tidak ada"
        self.assertEqual(build.validate_tka(name, b), [])

    def test_tka_page_renders(self):
        built = build.pages(site().topics, [], {}, site().maps, self.banks)
        page = built["tka.html"]
        self.assertNotIn("/*__TKA__*/", page)
        self.assertIn('class="home-link" href="index.html"', page)
        self.assertEqual([b["id"] for b in payload(page, "BANKS")], list(self.banks))
        self.assertIn('href="tka.html"', built["index.html"])

    def test_tka_page_has_swipe_mode(self):
        built = build.pages(site().topics, [], {})
        for needle in ('id="feedOpen"', '<dialog class="feed" id="feed"', "function makeFeed", 'get("mode") === "geser"',
                       "function swipeCheck", 'optsHTML(it, "sw-"'):
            self.assertIn(needle, built["tka.html"])
        self.assertIn('href="tka.html?mode=geser"', built["index.html"])


class TkaTypesTest(unittest.TestCase):
    """data/tka-types.json covers its banks exactly (specs/tka-item-types.md)."""

    def test_every_item_has_exactly_one_type(self):
        types = json.loads((ROOT / "data/tka-types.json").read_text(encoding="utf-8"))
        codes = [t["kode"] for s in types.values() for t in s["types"]]
        self.assertEqual(len(codes), len(set(codes)))
        for subject, s in types.items():
            items = {}
            for b in s["banks"]:
                for it in json.loads((ROOT / f"data/tka/{b}.json").read_text(encoding="utf-8"))["soal"]:
                    items[it["id"]] = it
            mapped = [i for t in s["types"] for i in t["contoh"]]
            self.assertEqual(sorted(mapped), sorted(items), subject)
            for t in s["types"]:
                self.assertIn(t["level"], (1, 2, 3))
                for i in t["contoh"]:
                    self.assertIn(items[i]["format"], t["format"], f"{t['kode']} {i}")

    def test_every_bank_has_a_template(self):
        types = json.loads((ROOT / "data/tka-types.json").read_text(encoding="utf-8"))
        listed = {b for s in types.values() for b in s["banks"]}
        self.assertEqual(listed, {p.stem for p in (ROOT / "data/tka").glob("*.json")})
        for subject in types:
            self.assertTrue((ROOT / f"specs/tka-templates/{subject}.md").exists(), subject)


class ModulesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modules, cls.maps, cls.types = site().modules, site().maps, site().tka_types

    def test_modules_are_valid(self):
        self.assertIn("vektor-gerak", self.modules)
        for name, mod in self.modules.items():
            self.assertEqual(build.validate_module(name, mod, self.maps, self.types), [], name)
            self.assertEqual(build.lint_module(name, mod), [], name)

    def test_validator_catches_problems(self):
        mod = copy(self.modules["vektor-gerak"])
        items = mod["tahap"][0]["soal"]
        by_format = {it["format"]: it for st in mod["tahap"] for it in st["soal"]}
        items.append(dict(items[0]))                                   # duplicate id
        mod["tahap"][1]["tahap"] = 7                                   # stages out of order
        mod["materi"][0]["simpul"] = ["NOPE-01"]                       # unknown map topic
        by_format["isian"]["kunci"] = "lima"                           # non-numeric key
        by_format["pilihan-ganda"]["kunci"] = 9                        # key outside the options
        by_format["benar-salah"]["kunci"] = [True]                     # wrong length
        tka_item = next(it for st in mod["tahap"] for it in st["soal"] if "tka" in it and it["format"] == "pilihan-ganda")
        tka_item["tka"] = {"tipe": "FIS-HITUNG", "acuan": ["FIS25-002"]}  # example of another type
        errors = " | ".join(build.validate_module("vektor-gerak", mod, self.maps, self.types))
        for needle in ("duplicate id", "numbered 1, 2, 3", "unknown topic", "numeric 'kunci'",
                       "index of one option", "one true/false", "acuan must list"):
            self.assertIn(needle, errors)

    def test_tka_format_must_match_type(self):
        mod = copy(self.modules["vektor-gerak"])
        it = next(i for st in mod["tahap"] for i in st["soal"] if i.get("tka", {}).get("tipe") == "FIS-ANALISIS")
        it["format"], it["kunci"] = "pilihan-ganda-kompleks", [0]
        errors = build.validate_module("vektor-gerak", mod, self.maps, self.types)
        self.assertTrue(any("not allowed for FIS-ANALISIS" in e for e in errors))

    def test_module_pages_render_and_link(self):
        pages = build.module_pages(self.modules, self.maps, {}, self.types)
        home = build.pages(site().topics, [], {}, self.maps, None, self.modules)["index.html"]
        for mod in self.modules.values():
            body = pages[f"modul-{mod['id']}.html"]
            self.assertNotIn("/*__MODULE__*/", body)
            self.assertIn(f"<title>{mod['title']}</title>", body)
            self.assertIn('class="home-link" href="index.html"', body)
            self.assertNotIn("</script><", body.split("const MOD")[1].split(";\n")[0])
            self.assertIn(f'href="modul-{mod["id"]}.html"', home)

    def test_tka_levels_come_from_the_types(self):
        """The "Setara TKA" badge levels are read from data/tka-types.json, not kept in the page."""
        page = build.module_pages(self.modules, self.maps, {}, self.types)["modul-vektor-gerak.html"]
        levels = payload(page, "MOD")["tka_levels"]
        used = {it["tka"]["tipe"] for st in self.modules["vektor-gerak"]["tahap"] for it in st["soal"] if "tka" in it}
        self.assertEqual(levels, {code: self.types[code]["level"] for code in used})
        self.assertNotIn("TKA_LEVEL", page)

    def test_printable_answers_recompute(self):
        """Every numeric answer in the printable module is re-derived by its content.check()."""
        for src in (ROOT / "print").glob("*/content.py"):
            spec = importlib.util.spec_from_file_location(f"print_{src.parent.name}", src)
            content = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(content)
            self.assertTrue(content.check(), src)

    def test_printable_pdf_is_published_and_linked(self):
        self.assertIsNotNone(build.module_pdf("vektor-gerak"), "print/vektor-gerak.pdf is missing")
        local = build.module_pages(self.modules, self.maps, {}, self.types)["modul-vektor-gerak.html"]
        hosted = build.module_pages(self.modules, self.maps, build.hosted_links(site()), self.types)["modul-vektor-gerak.html"]
        self.assertEqual(payload(local, "MOD")["pdf"], "modul-vektor-gerak.pdf")
        self.assertEqual(payload(hosted, "MOD")["pdf"], f"{build.PAGES_URL}modul-vektor-gerak.pdf")
        self.assertEqual(build.site_files(site())["modul-vektor-gerak.pdf"], build.module_pdf("vektor-gerak").read_bytes())

    def test_teacher_guide_pdf_is_published_and_linked(self):
        guide = build.module_pdf("vektor-gerak", guide=True)
        self.assertIsNotNone(guide, "print/vektor-gerak-guru.pdf is missing")
        local = build.module_pages(self.modules, self.maps, {}, self.types)["modul-vektor-gerak.html"]
        hosted = build.module_pages(self.modules, self.maps, build.hosted_links(site()), self.types)["modul-vektor-gerak.html"]
        self.assertEqual(payload(local, "MOD")["guru_pdf"], "modul-vektor-gerak-guru.pdf")
        self.assertEqual(payload(hosted, "MOD")["guru_pdf"], f"{build.PAGES_URL}modul-vektor-gerak-guru.pdf")
        self.assertEqual(build.site_files(site())["modul-vektor-gerak-guru.pdf"], guide.read_bytes())


class PathsTest(unittest.TestCase):
    """Learning paths: data/jalur/*.json, scripts/jalur.py, templates/_jalur.html (specs/jalur-spec.md)."""

    @classmethod
    def setUpClass(cls):
        cls.paths, cls.maps, cls.types = site().paths, site().maps, site().tka_types

    def test_paths_are_valid(self):
        self.assertIn("pengukuran", self.paths)
        self.assertIn("vektor", self.paths)
        for name, doc in self.paths.items():
            self.assertEqual(build.jalur.validate_jalur(name, doc, self.maps, self.types), [], name)
            self.assertEqual(build.jalur.lint_jalur(name, doc), [], name)

    def test_validator_catches_problems(self):
        doc = copy(self.paths["pengukuran"])
        items = {it["id"]: it for it in doc["soal"]}
        generated = next(it for it in doc["soal"] if it.get("gen") == "jangka-sorong")
        generated["varian"][0]["kunci"] = 99.9                          # key no longer matches its parameters
        practice = items[doc["unit"][0]["sendiri"][0]]
        practice["varian"] = practice["varian"][:1]                     # practice family with one variant
        pg = next(it for it in doc["soal"] if it["format"] == "pilihan-ganda" and it["varian"][0].get("salah"))
        pg["varian"][0]["salah"] = {"0": "M99"}                         # unknown misconception
        doc["unit"][1]["media"]["alat"] = ["papan-tulis"]               # unknown widget
        doc["unit"][2]["bersama"] = doc["unit"][2]["sendiri"][0]        # bersama must be a bertahap item
        doc["prasyarat"][0]["untuk"] = ["U99"]                          # unknown unit
        doc["paket"][0]["unit"] = doc["paket"][0]["unit"][1:]           # a pack drops a unit
        doc["soal"].append(dict(doc["soal"][0]))                        # duplicate id
        doc["status"] = "selesai"                                       # status is pilot or draf
        errors = " | ".join(build.jalur.validate_jalur("pengukuran", doc, self.maps, self.types))
        for needle in ("differs from generator", "needs at least two variants", "known misconception",
                       "unknown widget", "must be a stepped item", "unknown unit U99", "every unit exactly once",
                       "duplicate id", "status 'selesai'"):
            self.assertIn(needle, errors)

    def test_packs_follow_unit_order(self):
        doc = copy(self.paths["pengukuran"])
        self.assertEqual([u for p in doc["paket"] for u in p["unit"]], [u["id"] for u in doc["unit"]])
        doc["paket"][0]["unit"], doc["paket"][1]["unit"] = doc["paket"][1]["unit"], doc["paket"][0]["unit"]
        errors = build.jalur.validate_jalur("pengukuran", doc, self.maps, self.types)
        self.assertTrue(any("follow the paket order" in e for e in errors))

    def test_generators_give_known_answers(self):
        j = build.jalur
        self.assertEqual(j.g_jangka_sorong({"mm": 23, "k": 7})["kunci"], 23.7)
        self.assertEqual(j.g_jangka_sorong({"mm": 23, "k": 7, "satuan": "cm"})["kunci"], 2.37)
        self.assertEqual(j.g_mikrometer({"s": 7.5, "t": 22})["kunci"], 7.72)
        self.assertIn({"nilai": 7.22, "m": "M14"}, j.g_mikrometer({"s": 7.5, "t": 22})["salah"])  # half-millimetre missed
        self.assertEqual([j.sig_figs(x) for x in ("0,00520", "105,0", "20,07", "7,00", "0,4")], [3, 4, 4, 3, 1])
        self.assertEqual(j.g_ap_kali({"a": "3,52", "b": "2,1", "op": "×"})["kunci"], 7.4)
        self.assertEqual(j.g_ap_tambah({"a": "12,43", "b": "2,1", "op": "+"})["kunci"], 14.5)
        self.assertEqual(j.g_dimensi_pangkat({"target": {"T": 1}, "faktor": [{"L": 1}, {"L": 1, "T": -2}], "tanya": 0})["kunci"], 0.5)
        pipe = j.g_tka_pipa({"luar": {"mm": 18, "k": 6}, "tebal": {"s": 1.5, "t": 25}})
        self.assertEqual([pipe["opsi"][i] for i in pipe["kunci"]], ["14,60 mm", "15,00 mm"])  # inner diameter 15,10 mm
        # ruler and caliper in cm, split as the figures mark them: 2 cm + 1 small line + vernier line 8 = 2,18 cm
        self.assertEqual(j.g_jangka_sorong({"mm": 21, "k": 8, "satuan": "cm"})["kunci"], 2.18)
        self.assertEqual([s["kunci"] for s in j.g_jangka_sorong_tahap({"mm": 21, "k": 8, "satuan": "cm"})["langkah"]], [2, 1, 8, 2.18])
        self.assertEqual(j.g_mistar({"a": 15, "b": 62, "satuan": "cm"})["kunci"], 4.7)
        self.assertEqual([s["kunci"] for s in j.g_mikrometer_tahap({"s": 2.5, "t": 18})["langkah"]], [2, 0.5, 18, 2.68])
        self.assertEqual(j.g_tka_kedalaman({"mm": 31, "k": 8, "baut": "33,0", "posisi": 0, "satuan": "cm"})["opsi"][0], "0,12 cm")
        self.assertEqual([s["kunci"] for s in j.g_notasi_tahap({"x": "0,00305"})["langkah"]], [3, 3.05, -3])
        self.assertEqual([s["kunci"] for s in j.g_ap_hitung_tahap({"x": "0,04050"})["langkah"]], [2, 4])
        pick = j.g_ap_pilih({"opsi": ["0,05", "1,250", "20,4", "3,0"], "n": 3})
        self.assertEqual((pick["kunci"], pick["salah"]), (2, {"0": "M17", "1": "M18"}))
        with self.assertRaises(ValueError):
            j.g_ap_pilih({"opsi": ["2,0", "3,5"], "n": 2})                # two options with 2 significant figures
        with self.assertRaises(ValueError):
            j.round_sig("2,25", 2)                                       # a dropped 5: textbooks round it differently
        with self.assertRaises(ValueError):
            j.sig_figs("1500")                                           # ambiguous trailing zeros

    def test_vector_generators_give_known_answers(self):
        j = build.jalur
        self.assertEqual([j.vfmt(8, -6, "m/s"), j.vfmt(-1, 0), j.vfmt(0, 1), j.vfmt(0, 0)], ["8i − 6j m/s", "−i", "j", "0"])
        self.assertEqual(j._mag(12, "3,5"), (Decimal("12.5"), True))                        # exact, not rounded
        self.assertEqual(j._mag(2, 3), (Decimal("3.61"), False))
        legs = j.g_vek_komponen({"legs": [[6, 0], [-2, 0], [0, -3]], "besar": True})["langkah"]
        self.assertEqual([s["kunci"] for s in legs], [4, -3, 5])
        self.assertIn({"nilai": 8, "m": "M09"}, legs[0]["salah"])                          # distance east + west, not displacement
        minus = j.g_vek_jumlah({"a": [-3, 4], "b": [7, -1], "op": "−", "besar": True})["langkah"]
        self.assertEqual([s["kunci"] for s in minus], [-10, 5, 11.18])
        self.assertIn({"nilai": 10, "m": "M08"}, minus[0]["salah"])                        # B − A
        route = j.g_vek_rute({"legs": [[4, 0], [0, 3]], "kotak": 100, "t": 100})["langkah"]
        self.assertEqual([s["kunci"] for s in route], [700, 500, 7, 5])
        drone = j.g_tka_drone({"dari": [1, 1], "ke": [5, 4], "kotak": 100, "t": 50, "posisi": 0})
        self.assertEqual(drone["opsi"][drone["kunci"]], "8i + 6j m/s")
        two = j.g_tka_dua_rute({"rute1": [[4, 0], [0, 3]], "rute2": [[0, 5], [4, 0], [0, -2]], "kotak": 100, "t1": 140, "t2": 220,
                                "klaim": [{"jenis": "perpindahan-sama"}, {"jenis": "selisih-jarak", "nilai": 400},
                                          {"jenis": "kelajuan-sama"}, {"jenis": "kecepatan-sama"},
                                          {"jenis": "waktu-agar-kecepatan-sama", "nilai": 140}]})
        self.assertEqual(two["kunci"], [True, True, True, False, True])                  # same speed 5 m/s, different velocity
        courier = j.g_tka_kurir({"legs": [[6, 0], [0, 11], [0, -3]], "menit": 20, "posisi": 0})
        self.assertEqual(courier["opsi"][:2], ["30 km/jam", "60 km/jam"])               # displacement vs distance over 1/3 jam
        with self.assertRaises(ValueError):
            j.g_vek_sama({"panah": [{"dari": [0, 0], "ke": [1, 0], "label": "A"}, {"dari": [0, 1], "ke": [2, 1], "label": "P"}], "tanya": "A"})
        with self.assertRaises(ValueError):
            j.g_vek_arah({"x": 0, "y": 0, "posisi": 0})                                   # the zero vector has no direction
        with self.assertRaises(ValueError):
            j.g_vek_rute({"legs": [[1, 1]], "t": 1})                                     # a √2 leg has no exact length

    def test_motion_generators_give_known_answers(self):
        j = build.jalur
        self.assertIn("gerak", self.paths)
        pos = j.g_gr_posisi({"titik": [{"di": 1, "label": "P"}, {"di": 4, "label": "W"}], "acuan": 4, "benda": "P"})
        self.assertEqual(pos["kunci"], -3)
        self.assertIn({"nilai": 1, "m": "M03"}, pos["salah"])                              # the post number read as the position
        trip = j.g_gr_laju_tahap({"legs": [-30, 10], "t": 10})["langkah"]
        self.assertEqual([s["kunci"] for s in trip], [40, -20, 4, -2])
        self.assertIn({"nilai": 2, "m": "M05"}, trip[3]["salah"])                          # velocity without its sign
        self.assertEqual(j.g_gr_kmjam({"v": 90, "ke": "ms"})["kunci"], 25)
        self.assertEqual(j.g_gr_jarak_menit({"v": 36, "menit": 20})["kunci"], 12)
        self.assertEqual([s["kunci"] for s in j.g_gr_kmjam_tahap({"v": 54})["langkah"]], [54000, 3600, 15])
        self.assertEqual(j.g_gr_kmjam({"v": "2.5", "ke": "kmjam"})["kunci"], 9)
        self.assertEqual(j.g_gr_jarak_ms({"v": 72, "t": 30})["kunci"], 600)
        faster = j.g_gr_banding({"a": [36, "km/jam"], "b": [12, "m/s"], "nama": ["Mobil", "Sepeda"], "posisi": 0})
        self.assertEqual(faster["opsi"][faster["kunci"]], "Sepeda lebih cepat")
        self.assertEqual(faster["opsi"][int(next(k for k, m in faster["salah"].items() if faster["opsi"][int(k)] == "Mobil lebih cepat"))], "Mobil lebih cepat")  # bare numbers: 36 > 12
        same = j.g_gr_banding({"a": [15, "m/s"], "b": [54, "km/jam"], "nama": ["Burung", "Motor"], "posisi": 1})
        self.assertEqual(same["opsi"][same["kunci"]], "Keduanya sama cepat")
        kinds = [j.g_gr_jenis({"v0": v0, "a": a, "posisi": 0}) for v0, a in [(10, 2), (-8, -1), (-12, 3), (20, 0)]]
        self.assertEqual([k["opsi"][k["kunci"]] for k in kinds], [j.JENIS[0], j.JENIS[0], j.JENIS[1], j.JENIS[2]])
        self.assertEqual(j.g_gr_a({"v0": 54, "v1": 0, "t": 3, "kmjam": True})["kunci"], -5)
        self.assertEqual(j.g_gr_v1({"v0": 6, "a": -2, "t": 5})["kunci"], -4)
        xt = [[0, 0], [4, 20], [6, 20], [10, 8]]
        self.assertEqual(j.g_graf_kemiringan({"titik": xt, "ruas": 2})["kunci"], -3)
        self.assertEqual(j.g_graf_baca({"titik": xt, "baca": 2})["kunci"], 10)
        self.assertEqual([j.g_xt_jarak({"titik": xt, "tanya": t})["kunci"] for t in ("jarak", "perpindahan")], [32, 8])
        self.assertEqual(j.g_graf_pilih({"jenis": "x-t", "titik": xt, "tanya": "diam"})["kunci"], 1)
        with self.assertRaises(ValueError):
            j.g_graf_pilih({"jenis": "x-t", "titik": [[0, 0], [2, 4], [4, 8]], "tanya": "tercepat"})  # two segments equally steep
        vt = [[0, 0], [4, 12], [10, 12], [13, 0]]
        self.assertEqual(j.g_vt_luas({"titik": vt, "luas": [0, 2]})["kunci"], 114)
        self.assertEqual([s["kunci"] for s in j.g_vt_tahap({"titik": [[0, 4], [5, 14]], "ruas": 0})["langkah"]], [2, 45])
        cars = j.g_tka_dua_mobil({"titik": [[0, 0], [4, 16], [8, 16]], "titik2": [[0, 10], [8, 10]], "t": 8, "posisi": 0})
        self.assertEqual(cars["opsi"][cars["kunci"]], "16 m")
        stop = j.g_tka_henti({"v0": 20, "reaksi": "0.5", "henti": "4.5", "posisi": 0})
        self.assertEqual(stop["opsi"][stop["kunci"]], "50 m")
        plan = j.g_tka_jadwal({"km": 12, "menit": 20, "strategi": [[[36, None]], [[30, None]], [[48, 10], [24, None]], [[60, 5], [20, None]]]})
        self.assertEqual(plan["kunci"], [True, False, True, False])                    # 60 then 20 km/jam averages 40 but takes 26 min

    def test_glbb_generators_give_known_answers(self):
        j = build.jalur
        self.assertIn("glbb", self.paths)
        self.assertEqual(j.g_gb_x({"x0": 50, "v": -3, "t": 12})["kunci"], 14)
        self.assertEqual([s["kunci"] for s in j.g_gb_papasan_tahap({"d": 240, "va": 7, "vb": 5})["langkah"]], [12, 20, 140])
        chase = j.g_gb_susul_tahap({"d": 60, "va": 15, "vb": 10})["langkah"]
        self.assertEqual([s["kunci"] for s in chase], [5, 12, 180])
        self.assertIn({"nilai": 25, "m": "M05"}, chase[0]["salah"])                      # speeds added while overtaking
        self.assertEqual(j.g_gb_v({"v0": 25, "a": -2, "t": 8})["kunci"], 9)
        s = j.g_gb_s({"v0": 3, "a": 1, "t": 6})
        self.assertEqual(s["kunci"], 36)
        self.assertIn({"nilai": 54, "m": "M07"}, s["salah"])                             # the ½ dropped
        self.assertEqual(j.g_gb_v2({"tanya": "v", "v0": 20, "a": -4, "s": 32})["kunci"], 12)
        self.assertEqual(j.g_gb_v2({"tanya": "s", "v0": 25, "v": 0, "a": -5})["kunci"], 62.5)
        self.assertEqual([x["kunci"] for x in j.g_gb_henti_tahap({"v0": 15, "a": 3})["langkah"]], [5, 37.5])
        self.assertEqual(j.g_gb_henti_banding({"s1": 5, "k": 3})["kunci"], 45)
        self.assertEqual([j.g_gb_jatuh(p)["kunci"] for p in ({"tanya": "t", "h": 125}, {"tanya": "v", "h": "7.2"}, {"tanya": "h", "t": "1.5"})], [5, 12, 11.25])
        with self.assertRaises(ValueError):
            j.g_gb_jatuh({"tanya": "t", "h": 30})                                        # √6 s is not exact
        self.assertEqual(j.g_gb_luas({"titik": [[0, 0], [4, 10], [12, 10], [16, 0]], "luas": [0, 2]})["kunci"], 120)
        catch = j.g_tka_gb_susul({"a": 2, "v": 10, "posisi": 0})
        self.assertEqual(catch["opsi"][catch["kunci"]], "100 m")
        self.assertIn("50 m", catch["opsi"])                                             # B's distance when the speeds are equal
        self.assertEqual(j.g_tka_gb_rem({"reaksi": "0.5", "jarak": 30, "pilihan": [[10, 5], [20, 5], [15, "7.5"], [18, 6]]})["kunci"], [True, False, True, False])
        drop = j.g_tka_gb_jatuh({"t": 3, "jeda": 1, "posisi": 0})
        self.assertEqual(drop["opsi"][drop["kunci"]], "25 m")

    def test_math_generators(self):
        """Aljabar path: keys of exponents, roots, logarithms and linear programming are recomputed exactly."""
        j = build.jalur
        frac = j.GEN["pk-pecahan"]({"a": 4, "b": 6, "var": [["m", 1, 3], ["n", 2, 0]], "pos": 0})
        self.assertEqual(frac["opsi"][frac["kunci"]], "[[2n²|3m²]]")
        self.assertEqual(j.GEN["pk-negatif"]({"a": 5, "n": 2})["opsi"][0], "[[1|25]]")
        self.assertEqual(j.GEN["pk-campur-tahap"]({"a": 3, "b": 2, "m": 2, "n": 2, "c": 3})["langkah"][-1]["kunci"], 24)
        rat = j.GEN["ak-rasional"]({"k": 4, "a": 3, "c": 5, "pos": 2})
        self.assertEqual(rat["opsi"][rat["kunci"]], "3 − √5")
        self.assertEqual(j.GEN["ak-kali"]({"a": 5, "r1": 2, "b": 6, "r2": 3, "q": 6})["kunci"], 30)
        with self.assertRaises(ValueError):
            j.GEN["ak-rasional"]({"k": 5, "a": 3, "c": 5})  # 5/4 is not a whole coefficient
        self.assertEqual(j.GEN["lg-tiga"]({"suku": [[2, 4], [3, 9], [5, 125]]})["kunci"], 7)
        chain = j.GEN["lg-rantai"]({"a": 5, "b": 2, "c": [1, 5], "pos": 1})
        self.assertEqual(chain["opsi"][chain["kunci"]], "−1")
        cut = j.GEN["pl-potong"]({"a": 6, "b": -2, "c": 12, "pos": 0})
        self.assertEqual(cut["opsi"][0], "(2, 0) dan (0, −6)")
        region = [[2, 1, "≤", 16], [1, 2, "≤", 14], [1, 0, "≥", 0], [0, 1, "≥", 0]]
        self.assertEqual(j._pojok(region), [(0, 0), (8, 0), (6, 4), (0, 7)])
        self.assertEqual(j.GEN["pl-optimum"]({"pt": region, "f": [40, 30], "cari": "maks"})["kunci"], 360)
        self.assertEqual(j.GEN["pl-optimum"]({"pt": region, "f": [1, 5], "cari": "maks"})["kunci"], 35)  # at (0, 7), not where the lines meet
        model = j.GEN["pl-model"]({"kendala": [[1, 1, "≤", 100], [40000, 60000, "≤", 4800000]], "pos": 0})
        self.assertEqual(model["opsi"][0], "{x + y ≤ 100; 2x + 3y ≤ 240; x ≥ 0; y ≥ 0}")
        pick = j.GEN["pl-uji-titik"]({"pt": [[3, 2, "≥", 6], [1, 1, "<", 5]], "calon": [[2, 3], [1, 2]]})
        self.assertEqual(pick["kunci"], 1)  # (2, 3) lies on the dashed line x + y = 5

    def test_sequence_and_function_generators(self):
        """Barisan-fungsi path: sequence, series, composition and inverse keys are recomputed exactly."""
        g = build.jalur.GEN
        self.assertEqual(g["ar-rumus"]({"a": -1, "b": 2, "pos": 0})["opsi"][0], "Uₙ = 2n − 3")
        self.assertEqual([s["kunci"] for s in g["ar-dua-tahap"]({"p": 5, "up": 18, "q": 9, "uq": 6, "n": 3})["langkah"]], [-3, 30, 24])
        self.assertEqual(g["ar-deret"]({"a": 3, "b": 4, "akhir": 43})["kunci"], 253)
        with self.assertRaises(ValueError):
            g["ar-deret"]({"a": 3, "b": 4, "akhir": 44})  # 44 is not a term
        self.assertEqual(g["geo-dua"]({"p": 3, "up": 3, "q": 6, "uq": 81, "n": 8})["kunci"], 729)
        self.assertEqual(g["geo-jumlah"]({"a": 32, "r": [1, 2], "n": 5})["kunci"], 62)
        ratio = g["geo-rasio"]({"suku": [[16, 27], [8, 9], [4, 3], 2], "pos": 0})
        self.assertEqual(ratio["opsi"][0], "[[3|2]]")
        comp = g["fn-komposisi"]({"f": [1, 2], "g": [2, -3, 1], "urut": "gf", "pos": 0})
        self.assertEqual(comp["opsi"][:3], ["4x² − 2x", "2x² − 6x + 5", "4x² − 6x"])  # right, f∘g, (2x + 1)² taken as 4x² + 1
        self.assertEqual(g["fn-cari-dalam"]({"f": [-3, 2], "h": [5, -6, 4], "pos": 0})["opsi"][0], "2x² − 3x + 4")
        self.assertEqual(g["fn-cari-luar"]({"g": [-1, 2], "h": [-3, 2, 4], "x": 2})["kunci"], 9)
        self.assertEqual(g["inv-nilai"]({"a": 2, "b": 3, "c": 5, "y": 3})["kunci"], 6)
        self.assertEqual(g["fn-bagi"]({"f": [-9, 0, 1], "g": [3, 1], "pos": 0})["opsi"][0], "x − 3")

    def test_force_and_fluid_generators(self):
        """Gaya-fluida path: vector, Newton and fluid keys are recomputed; inexact roots and stopping ties are refused."""
        g = build.jalur.GEN
        res = g["gf-resultan"]({"f1": 5, "f2": 3, "sudut": 60})
        self.assertEqual(res["kunci"], 7)
        self.assertIn({"nilai": 8, "m": "M01"}, res["salah"])  # added like plain numbers
        with self.assertRaises(ValueError):
            g["gf-uraikan-tahap"]({"F": 50, "sudut": 53, "lain": -6})  # √2176 is not exact
        self.assertEqual([s["kunci"] for s in g["gf-sistem-tahap"]({"m1": 6, "m2": 4, "F": 30})["langkah"]], [10, 3, 12])
        self.assertEqual(g["gf-miring"]({"sudut": 30, "m": 5, "tanya": "a"})["kunci"], 5)
        diam = g["gf-pascal-d"]({"d1": 2, "d2": 10, "F1": 50, "tanya": "F2"})
        self.assertEqual((diam["kunci"], diam["salah"][0]["m"]), (1250, "M27"))  # diameter not squared gives 250
        self.assertEqual(g["gf-semu"]({"w": 60, "ws": 45, "tanya": "V"})["kunci"], 1.5)  # liter
        self.assertEqual(g["gf-tka-rem"]({"jarak": 45, "pilihan": [[20, "0.5", 20000, 4000], [15, "0.5", 20000, 4000]]})["kunci"], [False, True])
        with self.assertRaises(ValueError):
            g["gf-tka-rem"]({"jarak": 50, "pilihan": [[20, "0.5", 20000, 4000]]})  # stops exactly at the obstacle

    def test_english_generators_and_stepped_choice(self):
        """Inggris-xi path: verb forms follow subject and time; bertahap-pg steps are validated like choices."""
        g, j = build.jalur.GEN, build.jalur
        eat = ["eat", "eats", "ate", "eating"]
        now = g["en-kata-kerja"]({"v": eat, "waktu": "kini", "tunggal": True, "pos": 0})
        self.assertEqual((now["opsi"][0], now["salah"]["1"]), ("eats", "M01"))
        self.assertEqual(g["en-kata-kerja"]({"v": eat, "waktu": "kini", "tunggal": False, "pos": 0})["opsi"][0], "eat")
        past = g["en-kata-kerja"]({"v": ["sweep", "sweeps", "swept", "sweeping"], "waktu": "lampau", "tunggal": False, "salah_v2": "sweeped", "pos": 0})
        self.assertEqual(past["opsi"][0], "swept")
        self.assertIn("sweeped", past["opsi"])
        read = g["en-kata-kerja"]({"v": ["read", "reads", "read", "reading"], "waktu": "lampau", "tunggal": True, "pos": 0})
        self.assertEqual(len(set(read["opsi"])), len(read["opsi"]))  # V1 = V2 does not give a duplicate option
        self.assertEqual(g["en-bantu"]({"waktu": "lampau", "tunggal": True})["kunci"], 2)  # Did
        self.assertEqual(g["en-be"]({"subjek": "jamak", "waktu": "lampau"})["opsi"][g["en-be"]({"subjek": "jamak", "waktu": "lampau"})["kunci"]], "were")
        doc = json.loads((ROOT / "data/jalur/inggris-xi.json").read_text(encoding="utf-8"))
        item = next(it for it in doc["soal"] if it["format"] == "bertahap-pg")
        item["varian"][0]["langkah"][0]["kunci"] = 9
        item["varian"][0]["langkah"][1]["salah"] = {"0": "M99"}
        errors = " | ".join(j.validate_jalur("inggris-xi", doc, self.maps, self.types))
        self.assertIn("langkah 1 kunci must be the index of one option", errors)
        self.assertIn("langkah 2 salah must map wrong option indexes", errors)

    def test_chemistry_generators(self):
        """Atom-periodik path: Aufbau order, last-electron quantum numbers (first electron +½), golongan and periode."""
        g, j = build.jalur.GEN, build.jalur
        self.assertEqual(j.km_text(j.km_konfig(19)), "1s² 2s² 2p⁶ 3s² 3p⁶ 4s¹")  # 4s before 3d
        self.assertEqual(j.km_kulit(35), [2, 8, 18, 7])
        self.assertEqual(j.km_qn(28), (3, 2, 0, -1))  # 3d⁸: five up, then three down
        self.assertEqual(j.km_dari_qn(2, 1, -1, -1), 8)  # 2p⁴
        self.assertEqual(j.km_dari_qn(4, 1, 0, -1), 35)  # 4p⁵
        self.assertEqual(j.km_letak(26)[:3], (8, "B", 4))
        self.assertEqual(j.km_letak(2)[:3], (8, "A", 1))  # helium sits in VIIIA
        with self.assertRaises(ValueError):
            j.km_konfig(24)  # chromium breaks Aufbau and is refused
        ion = g["km-partikel"]({"Z": 12, "A": 24, "q": 2, "tanya": "e"})
        self.assertEqual((ion["kunci"], ion["salah"][0]["m"]), (10, "M09"))
        self.assertEqual(g["km-atom-rumus"]({"rumus": "Al2(SO4)3", "unsur": "O"})["kunci"], 12)
        k = g["km-kulit"]({"Z": 19, "tanya": "valensi"})
        self.assertEqual(k["kunci"], 1)
        self.assertIn({"nilai": 9, "m": "M15"}, k["salah"])  # 2 8 9 instead of 2 8 8 1
        letak = g["km-letak"]({"Z": 13, "posisi": 0})
        self.assertEqual(letak["opsi"][letak["kunci"]], "golongan IIIA, periode 3")

    def test_path_pages_render_and_link(self):
        pages = build.path_pages(self.paths, self.maps, {})
        home = build.render_site(site(), {})["index.html"]
        for doc in self.paths.values():
            body = pages[f"jalur-{doc['id']}.html"]
            self.assertNotIn("/*__JALUR__*/", body)
            self.assertIn(f"<title>{doc['title']}</title>", body)
            self.assertIn('class="home-link" href="index.html"', body)
            data = payload(body, "J")
            self.assertEqual(data["map_page"], f"peta-{doc['map']}.html")
            for code in {c for u in doc["unit"] for c in u.get("simpul", [])}:
                self.assertIn(code, data["topics"], doc["id"])
            self.assertIn(f'href="jalur-{doc["id"]}.html"', home)
        self.assertIn("jalur-pengukuran.html", build.page_names(site()))
        self.assertIn("jalur-vektor.html", build.page_names(site()))

    def test_path_teacher_guide_is_published_and_linked(self):
        guide = build.path_guide_pdf("gerak")
        self.assertIsNotNone(guide, "print/jalur-gerak-guru.pdf is missing")
        local = build.path_pages(self.paths, self.maps, {})["jalur-gerak.html"]
        hosted = build.path_pages(self.paths, self.maps, build.hosted_links(site()))["jalur-gerak.html"]
        self.assertEqual(payload(local, "J")["guru_pdf"], "jalur-gerak-guru.pdf")
        self.assertEqual(payload(hosted, "J")["guru_pdf"], f"{build.PAGES_URL}jalur-gerak-guru.pdf")
        self.assertNotIn("guru_pdf", payload(build.path_pages(self.paths, self.maps, {})["jalur-vektor.html"], "J"))
        self.assertEqual(build.site_files(site())["jalur-gerak-guru.pdf"], guide.read_bytes())

    def test_teacher_view_reads_codes_of_every_path(self):
        """The teacher view finds the code by the path's own kode, so a pasted share text works for every path."""
        template = build.read_template("_jalur.html")
        self.assertIn('new RegExp(J.kode + "\\\\d\\\\|.*")', template)
        self.assertNotIn("UKUR", template)

    def test_template_draws_every_widget_and_figure(self):
        template = build.read_template("_jalur.html")
        for name in build.jalur.WIDGETS:
            self.assertIn(f'WIDGET["{name}"]', template)
        for name in build.jalur.FIGURES:
            self.assertIn(f'"{name}":', template.split("const FIG = {")[1].split("};")[0])


class HomeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = build.render_site(site(), {})["index.html"]

    def test_home_page_lists_every_subject(self):
        self.assertNotIn("__SUBJECT_CARDS__", self.home)
        self.assertIn('href="peta.html"', self.home)
        for m in site().maps.values():
            self.assertIn(f'href="peta-{m["id"]}.html"', self.home, m["id"])

    def test_home_page_groups_subjects(self):
        self.assertNotIn("<!--__", self.home)
        self.assertNotIn("__N_", self.home)
        self.assertNotIn("/*__HOME__*/", self.home)
        groups = site().groups
        self.assertEqual([g["id"] for g in groups], ["umum", "ipa", "ips", "bahasa", "lanjut"])
        names = {g["id"]: g["name"] for g in groups}
        panels = {g["id"]: self.home.split(f'id="panel-{g["id"]}"')[1].split('class="gpanel"')[0] for g in groups}
        for s in site().subjects:
            card = f'data-sid="{s["id"]}"'
            self.assertIn(card, panels[s["group"]], s["id"])
            self.assertNotIn('<span class="flag">', panels[s["group"]].split(card)[1].split("</a>")[0], s["id"])
            for g in s.get("also", []):
                self.assertIn(card, panels[g], s["id"])
                self.assertIn(f'<span class="flag">{names[s["group"]]}</span>', panels[g].split(card)[1].split("</a>")[0])
        self.assertIn('href="peta-matematika.html?lanjut=1"', panels["lanjut"])
        data = payload(self.home, "HOME")
        self.assertEqual(list(data["subjects"]["matematika-tingkat-lanjut"]["grades"]), ["XI", "XII"])
        self.assertEqual(list(data["subjects"]["fisika"]["grades"]), ["X", "XI", "XII"])

    def test_lanjut_subject_without_tags_is_left_out(self):
        """A Tingkat Lanjut card needs tagged topics in its parent map; without them it would open an empty map."""
        maps = copy(site().maps)
        for d in maps["sejarah"]["domains"]:
            for t in d["topics"]:
                t.pop("lanjut", None)
        _, data = build.home_sections(maps, site().topics, 0, site().tka, site().modules, site().banks,
                                      site().subjects, site().groups)
        self.assertNotIn("sejarah-tingkat-lanjut", data["subjects"])
        self.assertIn("matematika-tingkat-lanjut", data["subjects"])

    def test_subject_pages_link_home(self):
        built = build.render_site(site(), {})
        for name in ["peta.html", "bank.html", "simulasi.html", "tka.html"] + [f"peta-{i}.html" for i in site().maps]:
            self.assertIn('class="home-link" href="index.html"', built[name], name)

    def test_root_index_forwards_to_docs(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('url=docs/', page)


class GeneratedCheckTest(unittest.TestCase):
    """scripts/check_generated.py accepts a good batch and rejects a bad one."""

    def item(self, **kw):
        it = {"id": "FISG-G001", "passage": None, "nomor": "1", "format": "pilihan-ganda",
              "kompetensi": "-", "subkompetensi": None, "indikator": "-",
              "soal": "Sebuah benda bermassa 2 kg didorong gaya 10 N. Berapa percepatannya?",
              "opsi": ["2 m.s⁻²", "5 m.s⁻²", "10 m.s⁻²", "20 m.s⁻²", "0,2 m.s⁻²"], "kunci": 1,
              "status_kunci": "usulan", "keyakinan_kunci": "tinggi", "alasan": "a = F/m = 10/2 = 5 m.s⁻²",
              "halaman": [], "catatan_transkripsi": [], "asal": "generated", "tipe": "FIS-HITUNG",
              "acuan": ["FIS25-012"]}
        it.update(kw)
        return it

    def run_check(self, items):
        bank = {"id": "fisika-test", "kode": "FISG", "mapel": "Fisika", "ujian": "uji",
                "sumber": {"berkas": None, "halaman": 0, "bentuk": "dibuat agen"}, "catatan": [], "teks": [],
                "soal": items}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "fisika-test.json"
            p.write_text(json.dumps(bank, ensure_ascii=False), encoding="utf-8")
            return check_generated.check(p, check_generated.load_types())

    def test_good_batch_passes(self):
        self.assertEqual(self.run_check([self.item()]), [])

    def test_bad_batch_fails(self):
        problems = self.run_check([self.item(tipe="FIS-NOPE"), self.item(id="FISG-G002", acuan=["BINW25-001"]),
                                   self.item(id="FISG-G003", status_kunci="resmi")])
        text = "\n".join(problems)
        self.assertIn("unknown tipe", text)
        self.assertIn("acuan", text)
        self.assertIn("status_kunci", text)


if __name__ == "__main__":
    unittest.main()
