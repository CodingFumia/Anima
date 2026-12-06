import pytest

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

    assert expression is None
    assert content == "Hello"
    assert parser.flush() == ("idle", "")


def test_missing_expression():
    parser = create_parser()

    assert parser.feed("Hello!") == (
        None,
        "Hello!"
    )
    assert parser.flush() == ("idle", "")


def test_streaming_after_expression():
    parser = create_parser()

    parser.feed("[expression:happy]")

    assert parser.feed("Hello") == (
        "happy",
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
        None,
        "[unknown]\nHello!"
    )
    assert parser.flush() == ("idle", "")


@pytest.mark.parametrize("reply, expected_expression, dialogue", [
    ("[embarrassed]\r\nThanks. [happy]", "embarrassed", "Thanks. "),
    ("[expression:oops][HAPPY][sad]\nNice!", "happy", "Nice!"),
    ("Hi [happy]there [expression:sad]!", "happy", "Hi there !"),
    ("No marker. [happy]", "happy", "No marker. "),
    ("[happy]", "happy", ""),
    ("[happy](https://example.test) and [docs][sad]", "idle",
     "[happy](https://example.test) and [docs][sad]"),
    ("[happy][mood]\n\n[mood]: /music", "idle", "[happy][mood]\n\n[mood]: /music"),
    ("[Luna](https://example.test) [sad]", "sad", "[Luna](https://example.test) "),
    ("[happy]\nUse `[sad]` and \\[embarrassed] here.", "happy",
     "Use `[sad]` and \\[embarrassed] here."),
    ("[happy]\n```text\n[sad]\n```\nDone [embarrassed]", "happy",
     "```text\n[sad]\n```\nDone "),
    ("~~~text\n[happy]\n~~~\n[embarrassed]", "embarrassed", "~~~text\n[happy]\n~~~\n"),
    (" [happy]\n\nHi [expression:", "happy", "Hi [expression:"),
])
def test_stream_output_is_independent_of_chunk_boundaries(reply, expected_expression, dialogue):
    partitions = [[reply], list(reply)]
    partitions.extend([reply[:index], reply[index:]] for index in range(len(reply)))

    for chunks in partitions:
        parser = create_parser()
        events = [parser.feed(chunk) for chunk in chunks]
        events.append(parser.flush())
        assert [expression for expression, _ in events if expression is not None] == [
            expected_expression
        ]
        assert "".join(content for _, content in events) == dialogue


def test_incomplete_candidate_has_bounded_lookahead():
    parser = create_parser()
    text = "[" + "x" * parser.MAX_MARKER_LENGTH
    assert parser.feed(text) == (None, text)
    assert parser.feed(" [happy]!") == ("happy", " !")
