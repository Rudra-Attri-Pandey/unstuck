"""Verify that required context stays intact as history shrinks."""

import pytest

from unstuck import RequiredContextOverflow, SmartMemory


def test_pins_survive_history_compaction():
    memory = SmartMemory(max_tokens=180, output_reserve=0)
    memory.set_system("Keep the plan concise.")
    memory.pin("goal", "deliverable", "Write a report.")
    memory.pin("constraint", "length", "Two pages.")
    memory.pin("fact", "count", "Three cases verified.")
    for index in range(12):
        memory.add("assistant", f"{index}: " + "details " * 25)
    assert memory.summaries_made > 0
    assert memory.total_tokens() <= memory.budget()
    assert [message["content"] for message in memory.window()[:4]] == [
        "Keep the plan concise.",
        "Pinned goal (deliverable): Write a report.",
        "Pinned constraint (length): Two pages.",
        "Pinned fact (count): Three cases verified.",
    ]


def test_oversized_single_turn_fits_alongside_required_context():
    memory = SmartMemory(max_tokens=40, output_reserve=0)
    memory.pin("goal", "answer", "Answer the question.")
    memory.add("user", "x" * 10000)
    assert memory.window()[-1]["content"].endswith("...[trimmed]")
    assert memory.total_tokens() <= memory.budget()


def test_required_context_can_use_all_available_space():
    memory = SmartMemory(output_reserve=0)
    memory.pin("constraint", "length", "Be brief.")
    memory.max_tokens = memory.total_tokens()
    memory.add("user", "Prioritize this history if space permits.")
    assert len(memory.window()) == 1


def test_pin_replacement_and_failed_updates_are_atomic():
    memory = SmartMemory(max_tokens=40, output_reserve=0)
    memory.set_system("Be concise.")
    memory.pin("fact", "count", "Two.")
    memory.pin("fact", "count", "Three.")
    before = memory.window()
    with pytest.raises(RequiredContextOverflow) as failure:
        memory.pin("fact", "count", "x" * 1000)
    assert failure.value.required_tokens > failure.value.budget == 40
    with pytest.raises(RequiredContextOverflow):
        memory.set_system("x" * 1000)
    assert memory.window() == before
    assert memory.window()[-1]["content"] == "Pinned fact (count): Three."


def test_pins_can_be_removed_after_budget_reduction():
    memory = SmartMemory(output_reserve=0)
    memory.pin("goal", "answer", "Answer the question.")
    snapshot = memory.window()
    snapshot[0]["content"] = "Changed copy."
    assert memory.window()[0]["content"] == "Pinned goal (answer): Answer the question."
    memory.max_tokens = 1
    with pytest.raises(RequiredContextOverflow):
        memory.window()
    assert memory.unpin("goal", "answer")
    assert not memory.unpin("goal", "answer")
    assert memory.window() == []
