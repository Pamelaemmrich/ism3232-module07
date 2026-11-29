import database
from agent import SupportChatbot
from fake_model import FakeModel
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from tools import SpokewellTools


class SilentModel:
    """A model that never has an answer. It stands in for Ollama being switched off."""

    def decide(self, instructions, history, tools):
        return None


def make_bot(tmp_path, model):
    """Build a chatbot over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return SupportChatbot("Sunny", "Be friendly.", SpokewellTools(db_file), model)


def ask_for_tool(name, arguments):
    """Build the decision a model returns when it wants a tool."""
    return {"tool": name, "arguments": arguments}


def test_model_chosen_lookup_answers_from_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool("look_up_repair", {"ticket_id": "R201"}),
            {"text": "Your bike R201 is ready."},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("Is my repair R201 ready?")
    assert (
        bot.history[1]["content"] == "Repair R201 is ready. Pickup date is 2026-11-18."
    )


def test_made_up_pickup_date_never_reaches_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool(
                "request_pickup_change",
                {"ticket_id": "R202", "new_date": "2026-12-01"},
            ),
            {"text": "What date would you like?"},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("Please change the pickup date on repair R202")
    assert database.waiting_requests(bot.tools.db_file) == []


def test_keyword_model_still_answers_when_the_first_model_is_silent(tmp_path):
    model = FallbackModel(SilentModel(), KeywordModel())
    bot = make_bot(tmp_path, model)
    bot.respond("Where is repair R200?")
    assert (
        bot.history[1]["content"]
        == "Repair R200 is in repair. Pickup date is 2026-11-20."
    )
