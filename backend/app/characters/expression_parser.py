import re


class ExpressionParser:
    MARKER = re.compile(r"\[(expression:\s*)?([a-z0-9_-]+)\]", re.IGNORECASE | re.ASCII)
    PARTIAL_MARKER = re.compile(r"\[(?:expression:\s*)?[a-z0-9_-]*", re.IGNORECASE | re.ASCII)
    SPECIAL = re.compile(r"[\\`~\[]")
    MAX_MARKER_LENGTH = 96

    def __init__(
        self,
        allowed_expressions: set[str],
        default_expression: str = "idle",
    ):
        self.allowed_expressions = {name.lower(): name for name in allowed_expressions}
        self.default_expression = default_expression
        self.expression: str | None = None
        self._pending = ""
        self._leading_space = ""
        self._has_dialogue = False
        self._strip_header_newlines = False
        self._line_indent: int | None = 0
        self._code_delimiter = ""
        self._fenced_code = False

    def feed(self, token: str) -> tuple[str | None, str]:
        return self._consume(token, final=False)

    def flush(self) -> tuple[str | None, str]:
        return self._consume("", final=True)

    def _consume(self, token: str, *, final: bool) -> tuple[str | None, str]:
        data = self._pending + token
        output = []
        index = 0
        expression = None

        def append(text: str):
            if self._strip_header_newlines:
                text = text.lstrip("\r\n")
                if not text:
                    return
                self._strip_header_newlines = False

            if "\n" in text:
                line_tail = text.rsplit("\n", 1)[1]
                self._line_indent = len(line_tail) if not line_tail.strip(" ") else None
            elif self._line_indent is not None:
                self._line_indent = None if text.strip(" ") else self._line_indent + len(text)

            if not self._has_dialogue:
                if not text.strip():
                    self._leading_space += text
                    return
                output.append(self._leading_space)
                self._leading_space = ""
                self._has_dialogue = True
            output.append(text)

        while index < len(data):
            special = self.SPECIAL.search(data, index)
            end = special.start() if special else len(data)
            if end > index:
                append(data[index:end])
                index = end
                continue

            character = data[index]
            if character in "`~":
                end = index + 1
                while end < len(data) and data[end] == character:
                    end += 1
                if end == len(data) and not final:
                    break
                self._track_code(data[index:end])
            elif self._code_delimiter:
                end = index + 1
            elif character == "\\":
                if index + 1 == len(data) and not final:
                    break
                end = index + 2
            else:
                window_end = index + self.MAX_MARKER_LENGTH
                match = self.MARKER.match(data, index, window_end)
                if not match:
                    if (
                        not final
                        and len(data) < window_end
                        and self.PARTIAL_MARKER.fullmatch(data, index)
                    ):
                        break
                    end = index + 1
                else:
                    explicit, name = match.groups()
                    selected = self.allowed_expressions.get(name.lower())
                    is_control = selected is not None or explicit is not None
                    end = match.end()
                    label_end = self._markdown_label_end(
                        data, end, is_control=is_control, final=final
                    )
                    if label_end is None:
                        break
                    if label_end > end:
                        end = label_end
                    elif is_control:
                        if selected is not None and self.expression is None:
                            self.expression = expression = selected
                        if not self._has_dialogue:
                            self._leading_space = ""
                            self._line_indent = 0
                            self._strip_header_newlines = True
                        index = end
                        continue

            append(data[index:end])
            index = end

        self._pending = data[index:]
        if final:
            output.append(self._leading_space)
            self._leading_space = ""
            if self.expression is None:
                self.expression = expression = self.default_expression
        return expression, "".join(output)

    def _track_code(self, delimiter: str):
        at_line_start = self._line_indent is not None and self._line_indent <= 3
        if not self._code_delimiter:
            if at_line_start and len(delimiter) >= 3:
                self._code_delimiter = delimiter
                self._fenced_code = True
            elif delimiter.startswith("`"):
                self._code_delimiter = delimiter
        elif self._fenced_code:
            if at_line_start and delimiter.startswith(self._code_delimiter):
                self._code_delimiter = ""
                self._fenced_code = False
        elif delimiter == self._code_delimiter:
            self._code_delimiter = ""

    def _markdown_label_end(
        self, data: str, end: int, *, is_control: bool, final: bool
    ) -> int | None:
        # Wait for the next character so chunk boundaries cannot turn a link
        # label into a control marker.
        following = data[end:end + 1]
        if not following:
            return end if final else None
        if following in "(:":
            return end + 1
        if following == "[":
            limit = end + self.MAX_MARKER_LENGTH
            closing = data.find("]", end, limit)
            if closing == -1:
                return end if final or len(data) >= limit else None
            reference = self.MARKER.fullmatch(data, end, closing + 1)
            # Adjacent recognized markers are still controls.
            if is_control and reference and (
                reference[1] or reference[2].lower() in self.allowed_expressions
            ):
                return end
            return closing + 1
        return end
