import database
from tools import SpokewellTools


def make_tools(tmp_path):
    """Build tools over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return SpokewellTools(db_file)


def customer(text):
    """Build a history that holds one customer message."""
    return [{"role": "user", "content": text}]


def test_tool_list_has_the_four_tools(tmp_path):
    tools = make_tools(tmp_path)
    names = [tool.__name__ for tool in tools.tool_list()]
    assert names == [
        "look_up_repair",
        "check_part",
        "request_pickup_change",
        "check_request",
    ]


def test_lookup_finds_the_ticket_id_inside_a_sentence(tmp_path):
    tools = make_tools(tmp_path)
    sentence = "Where is R200?"
    reply = tools.run("look_up_repair", {"ticket_id": sentence}, customer(sentence))
    assert reply == "Repair R200 is in repair. Pickup date is 2026-11-20."


def test_check_part_finds_the_part_in_a_sentence(tmp_path):
    tools = make_tools(tmp_path)
    sentence = "Do you have a chain?"
    reply = tools.run("check_part", {"item": sentence}, customer(sentence))
    assert reply == "We have 10 of the chain in stock, at $12.50."


def test_pickup_change_waits_for_staff(tmp_path):
    tools = make_tools(tmp_path)
    said = customer("Please move R200 to 2026-12-01")
    arguments = {"ticket_id": "R200", "new_date": "2026-12-01"}
    reply = tools.run("request_pickup_change", arguments, said)
    assert reply == "Request 1 was sent to staff. The pickup date has not changed yet."
    assert database.find_request(tools.db_file, 1)["status"] == "waiting"
    assert database.find_repair(tools.db_file, "R200")["pickup_date"] == "2026-11-20"


def test_check_request_reports_what_staff_decided(tmp_path):
    tools = make_tools(tmp_path)
    database.add_change_request(tools.db_file, "R200", "2026-12-01")
    said = customer("What happened to request 1?")
    reply = tools.run("check_request", {"number": "1"}, said)
    assert reply == "Request 1 for repair R200 is waiting for staff."
    database.approve_request(tools.db_file, 1)
    reply = tools.run("check_request", {"number": "1"}, said)
    assert reply == "Request 1 for repair R200 was approved."


def test_unknown_tool_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run("delete_everything", {}, customer("Hello"))
    assert reply == "There is no tool named delete_everything."


def test_missing_ticket_id_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run("look_up_repair", {}, customer("Where is my bike?"))
    assert "The ticket ID is missing" in reply


def test_made_up_ticket_id_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "look_up_repair", {"ticket_id": "R201"}, customer("Where is R200?")
    )
    assert "has not given that ticket ID" in reply


def test_made_up_date_is_refused_and_nothing_is_filed(tmp_path):
    tools = make_tools(tmp_path)
    said = customer("Please change the pickup for R200")
    arguments = {"ticket_id": "R200", "new_date": "2026-12-01"}
    reply = tools.run("request_pickup_change", arguments, said)
    assert "has not given that date" in reply
    assert database.waiting_requests(tools.db_file) == []
