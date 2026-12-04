from app.characters.expression_parser import ExpressionParser


def create_parser():
    return ExpressionParser(
        allowed_expressions={
            "idle",
            "happy",
            "sad",
            "embarrassed"
        }
    )


def test_complete_expression():
    parser = create_parser()

    expression, content = parser.feed(
        "[expression:happy]\nHello!"
    )

    assert expression == "happy"
    assert content == "Hello!"


def test_split_expression():
    parser = create_parser()

    assert parser.feed("[exp") == (None, "")
    assert parser.feed("ression:") == (None, "")

    expression, content = parser.feed("happy]\nHi!")

    assert expression == "happy"
    assert content == "Hi!"


def test_unknown_expression():
    parser = create_parser()

    expression, content = parser.feed(
        "[expression:unknown]Hello"
    )

    assert expression == "idle"
    assert content == "Hello"


def test_missing_expression():
    parser = create_parser()

    assert parser.feed("Hello!") == (
        "idle",
        "Hello!"
    )


def test_streaming_after_expression():
    parser = create_parser()

    parser.feed("[expression:happy]")

    assert parser.feed("Hello") == (
        None,
        "Hello"
    )


def test_incomplete_expression():
    parser = create_parser()

    parser.feed("[expression:")

    assert parser.flush() == (
        "idle",
        "[expression:"
    )

def test_short_expression():
    parser = create_parser()

    assert parser.feed("[happy]\nHello!") == (
        "happy",
        "Hello!"
    )


def test_split_short_expression():
    parser = create_parser()

    assert parser.feed("[ha") == (None, "")
    assert parser.feed("ppy") == (None, "")

    assert parser.feed("]\nHello!") == (
        "happy",
        "Hello!"
    )


def test_uppercase_expression():
    parser = create_parser()

    assert parser.feed("[HAPPY]\nHello!") == (
        "happy",
        "Hello!"
    )


def test_unknown_short_expression():
    parser = create_parser()

    assert parser.feed("[unknown]\nHello!") == (
        "idle",
        "Hello!"
    )