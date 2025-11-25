from rc_agent import rewrite

def test_auto_learning():
    rc = ["DB lock during migration", "High write throughput"]
    fix = ["Added retry logic", "Created index on user_id"]
    out = rewrite(rc, fix, None)
    assert "learning_measure_paragraph" in out
    assert len(out["learning_measure_paragraph"]) > 0