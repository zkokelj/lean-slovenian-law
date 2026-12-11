from sltools.refreadings import OUT, load, render


def test_report_up_to_date():
    assert OUT.read_text(encoding="utf-8") == render()


def test_every_candidate_read_twice_with_known_verdicts():
    cands, readings = load()
    for k in cands:
        assert {"reading-1", "reading-2"} <= set(readings.get(k, {})), k
    for r in readings.values():
        for d in r.values():
            assert d["verdict"] in {"dangling", "intended", "extraction_error", "unclear"}


def test_candidates_up_to_date():
    import json

    from sltools.candidates import OUT as COUT, collect
    assert COUT.read_text(encoding="utf-8") == "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in collect())
