from src.make_labeling_app import render_page
from src.make_labeling_files import build_plan


def test_page_embeds_data_and_survives_script_closing_tags():
    items = [{"n": 1, "eid": "D1", "method": "fewshot", "hints": "Nothing flagged.",
              "dialogue": "a </script> b", "draft": "d", "note": "n"}]
    html = render_page(items)
    assert "D1" in html and "</script> b" not in html
    assert html.count("</script>") == 1


def test_plan_puts_second_method_right_after_main():
    plan = build_plan(["A", "B", "C"], "fewshot", "basic", ["B"])
    assert plan == [("A", "fewshot"), ("B", "fewshot"), ("B", "basic"), ("C", "fewshot")]
