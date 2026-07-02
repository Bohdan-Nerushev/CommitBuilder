import time

from commit_builder.cli.commands.create import MultilineInput


def test_multiline_input_should_timeout_before_typing() -> None:
    reader = MultilineInput("Prompt: ", 5.0)
    reader.start_time = time.time() - 6.0
    assert reader._should_timeout() is True


def test_multiline_input_should_timeout_after_typing() -> None:
    reader = MultilineInput("Prompt: ", 15.0)
    reader.has_typed = True
    reader.last_activity_time = time.time() - 71.0
    assert reader._should_timeout() is True


def test_multiline_input_no_timeout_after_typing_if_recent() -> None:
    reader = MultilineInput("Prompt: ", 15.0)
    reader.has_typed = True
    reader.last_activity_time = time.time() - 10.0
    assert reader._should_timeout() is False


def test_multiline_input_arrow_keys() -> None:
    reader = MultilineInput("Prompt: ", 10.0)
    reader.lines = ["abc", "def"]
    reader.cursor_row = 1
    reader.cursor_col = 3

    # Arrow up
    reader._handle_arrow("\x1b[A")
    assert reader.cursor_row == 0
    assert reader.cursor_col == 3

    # Arrow left
    reader._handle_arrow("\x1b[D")
    assert reader.cursor_col == 2

    # Arrow right
    reader._handle_arrow("\x1b[C")
    assert reader.cursor_col == 3

    # Arrow down
    reader._handle_arrow("\x1b[B")
    assert reader.cursor_row == 1
    assert reader.cursor_col == 3


def test_multiline_input_backspace() -> None:
    reader = MultilineInput("Prompt: ", 10.0)
    reader.lines = ["abc", "def"]
    reader.cursor_row = 1
    reader.cursor_col = 3

    # Backspace inside row
    reader._handle_backspace()
    assert reader.lines == ["abc", "de"]
    assert reader.cursor_col == 2

    # Backspace at start of row
    reader.cursor_col = 0
    reader._handle_backspace()
    assert reader.lines == ["abcde"]
    assert reader.cursor_row == 0
    assert reader.cursor_col == 3


def test_multiline_input_newline() -> None:
    reader = MultilineInput("Prompt: ", 10.0)
    reader.lines = ["abc"]
    reader.cursor_row = 0
    reader.cursor_col = 2

    reader._handle_newline()
    assert reader.lines == ["ab", "c"]
    assert reader.cursor_row == 1
    assert reader.cursor_col == 0


def test_multiline_input_insert_text() -> None:
    reader = MultilineInput("Prompt: ", 10.0)
    reader.lines = ["abc"]
    reader.cursor_row = 0
    reader.cursor_col = 1

    reader._handle_text("xyz")
    assert reader.lines == ["axyzbc"]
    assert reader.cursor_row == 0
    assert reader.cursor_col == 4


def test_multiline_input_insert_multiline_text() -> None:
    reader = MultilineInput("Prompt: ", 10.0)
    reader.lines = ["abc"]
    reader.cursor_row = 0
    reader.cursor_col = 1

    reader._handle_text("x\ny")
    assert reader.lines == ["ax", "ybc"]
    assert reader.cursor_row == 1
    assert reader.cursor_col == 1


def test_multiline_input_process_key() -> None:
    reader = MultilineInput("Prompt: ", 10.0)
    reader.lines = ["abc"]
    reader.cursor_row = 0
    reader.cursor_col = 3
    reader.has_typed = True

    # Enter key finishes input when text was already typed
    assert reader._process_key("\n") is True

    # Regular character doesn't finish input
    assert reader._process_key("d") is False
    assert reader.lines == ["abcd"]

    # Shift+Enter creates newline
    assert reader._process_key("\x1b[13;2u") is False
    assert reader.lines == ["abcd", ""]
    assert reader.cursor_row == 1
    assert reader.cursor_col == 0


def test_multiline_input_handle_enter_guard() -> None:
    reader = MultilineInput("Prompt: ", 15.0)
    reader.lines = ["abc"]
    reader.cursor_row = 0
    reader.cursor_col = 3
    reader.has_typed = False
    reader.start_time = time.time()

    # Enter within 200ms of startup without any typing must be ignored
    result = reader._handle_enter()
    assert result is False
    assert reader.lines == ["abc"]


def test_multiline_input_handle_enter_after_typing() -> None:
    reader = MultilineInput("Prompt: ", 15.0)
    reader.lines = ["abc"]
    reader.cursor_row = 0
    reader.cursor_col = 3
    reader.has_typed = True
    reader.start_time = time.time()

    # Enter must always finish input once user has typed something
    result = reader._handle_enter()
    assert result is True


def test_multiline_input_bracketed_paste() -> None:
    reader = MultilineInput("Prompt: ", 10.0)
    reader.lines = ["abc"]
    reader.cursor_row = 0
    reader.cursor_col = 1

    # Simulate bracketed paste input sequence
    # \x1b[200~hello\nworld\x1b[201~
    reader._insert_paste_content("\x1b[200~hello\nworld\x1b[201~")
    assert reader.lines == ["ahello", "worldbc"]
    assert reader.cursor_row == 1
    assert reader.cursor_col == 5
    assert reader.has_typed is True
