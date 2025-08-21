from assistant.extract import extract_appointments_from_text


def test_simple_extraction():
    text = "Project sync, Aug 23, 3PM. Discuss milestones."
    items = extract_appointments_from_text(text)
    assert isinstance(items, list)
    assert len(items) >= 1
    it = items[0]
    assert "start_iso" in it
