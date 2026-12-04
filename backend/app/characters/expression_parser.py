import re


class ExpressionParser:

    MARKER_PATTERN = re.compile(
        r"^\[(?:expression:\s*)?([a-zA-Z0-9_-]+)\]",
        re.IGNORECASE
    )

    MAX_HEADER_LENGTH = 96

    def __init__(
        self,
        allowed_expressions: set[str],
        default_expression: str = "idle"
    ):
        self.allowed_expressions = allowed_expressions
        self.default_expression = default_expression

        self.expression = default_expression
        self.buffer = ""
        self.resolved = False

    def feed(
        self,
        token: str
    ) -> tuple[str | None, str]:

        if self.resolved:
            return None, token

        self.buffer += token
        candidate = self.buffer.lstrip()

        if not candidate:
            return None, ""

        match = self.MARKER_PATTERN.match(candidate)

        if match:
            expression = match.group(1).lower()

            if expression in self.allowed_expressions:
                self.expression = expression

            content = candidate[match.end():].lstrip("\r\n")

            self.buffer = ""
            self.resolved = True

            return self.expression, content

        possible_marker = (
            candidate.startswith("[")
            and "]" not in candidate
            and len(self.buffer) < self.MAX_HEADER_LENGTH
        )

        if possible_marker:
            return None, ""

        return self.flush()

    def flush(self) -> tuple[str | None, str]:

        if self.resolved:
            return None, ""

        content = self.buffer

        self.buffer = ""
        self.resolved = True

        return self.default_expression, content