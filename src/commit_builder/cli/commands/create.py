import os
import select
import shutil
import subprocess
import sys
import termios
import time

import typer
from rich.console import Console

from commit_builder.application import (
    CreateCommitNameRequest,
    CreateCommitNameUseCase,
)
from commit_builder.cli.formatters import print_error, print_llm_response
from commit_builder.infrastructure.factories import AdapterFactory

app = typer.Typer(help="Generate commit naming and options")


def _fallback_input(prompt: str, timeout: float) -> str | None:
    print(prompt, end="", flush=True)
    try:
        rlist, _, _ = select.select([sys.stdin], [], [], timeout)
        if rlist:
            return sys.stdin.readline().strip()
    except (OSError, ValueError, AttributeError):
        return sys.stdin.readline().strip()
    print("\n⚠️ Timeout reached. Proceeding...")
    return None


class MultilineInput:
    def __init__(self, prompt: str, timeout: float) -> None:
        self.prompt = prompt
        self.timeout = timeout
        self.lines = [""]
        self.cursor_row = 0
        self.cursor_col = 0
        self.last_rendered_lines_count = 0
        self.has_typed = False
        self.start_time = time.time()
        self.last_activity_time = time.time()

    def read_interactive(self) -> str | None:
        sys.stdout.write("\x1b[?2004h")
        sys.stdout.flush()
        try:
            self._render()
            while not self._should_timeout():
                if self._check_and_process_input():
                    return self._get_result()
            print("\n⚠️ Timeout reached. Proceeding...")
            return None
        finally:
            sys.stdout.write("\x1b[?2004l")
            sys.stdout.flush()

    def _should_timeout(self) -> bool:
        current_time = time.time()
        if self.has_typed:
            return (current_time - self.last_activity_time) >= 70.0
        return (current_time - self.start_time) >= self.timeout

    def _get_result(self) -> str | None:
        val = "\n".join(self.lines).strip()
        return val if val else None

    def _check_and_process_input(self) -> bool:
        remaining = self._get_remaining_time()
        fd = sys.stdin.fileno()
        rlist, _, _ = select.select([fd], [], [], remaining if remaining > 0 else 0.1)
        if rlist:
            try:
                data = os.read(fd, 1024)
                if not data:
                    return False
                seq = data.decode("utf-8", errors="ignore")
                self.last_activity_time = time.time()
                finished = self._process_sequence(seq)
                if not finished:
                    self._render()
                return finished
            except OSError:
                return False
        return False

    def _get_remaining_time(self) -> float:
        current_time = time.time()
        if self.has_typed:
            return 70.0 - (current_time - self.last_activity_time)
        return self.timeout - (current_time - self.start_time)

    def _process_key(self, seq: str) -> bool:
        return self._process_sequence(seq)

    def _process_sequence(self, seq: str) -> bool:
        if "\x1b[200~" in seq:
            self._handle_bracketed_paste(seq)
            return False

        if seq.startswith("\x1b[") and len(seq) >= 3 and seq[2] in ("A", "B", "C", "D"):
            self._handle_arrow(seq[:3])
            if len(seq) > 3:
                return self._process_sequence(seq[3:])
            return False

        is_newline_seq = seq in ("\x1b\r", "\x1b\n", "\x1b[13;2u", "\x1b[27;2;13~")
        if is_newline_seq:
            self._handle_newline()
            return False

        if seq in ("\n", "\r", "\r\n"):
            return self._handle_enter()

        if seq in ("\x7f", "\x08"):
            self._handle_backspace()
            return False

        if seq.startswith("\x1b"):
            return False

        self._handle_text(seq)
        return False

    def _handle_enter(self) -> bool:
        elapsed = time.time() - self.start_time
        if not self.has_typed and elapsed < 0.2:
            return False
        self._finish_input()
        return True

    def _handle_bracketed_paste(self, initial_seq: str) -> None:
        paste_content = initial_seq
        fd = sys.stdin.fileno()
        while "\x1b[201~" not in paste_content:
            rlist, _, _ = select.select([fd], [], [], 0.1)
            if rlist:
                try:
                    data = os.read(fd, 1024)
                    if not data:
                        break
                    paste_content += data.decode("utf-8", errors="ignore")
                except OSError:
                    break
            else:
                break
        self._insert_paste_content(paste_content)

    def _insert_paste_content(self, paste_content: str) -> None:
        start_idx = paste_content.find("\x1b[200~")
        end_idx = paste_content.find("\x1b[201~")
        if start_idx != -1 and end_idx != -1:
            clean_text = paste_content[start_idx + 6 : end_idx]
            self._handle_text(clean_text)

    def _process_non_arrow_key(self, seq: str) -> None:
        is_newline_seq = seq in ("\x1b\r", "\x1b\n", "\x1b[13;2u", "\x1b[27;2;13~")
        if is_newline_seq:
            self._handle_newline()
        elif seq in ("\x7f", "\x08"):
            self._handle_backspace()
        else:
            self._handle_text(seq)

    def _finish_input(self) -> None:
        diff_rows = len(self.lines) - 1 - self.cursor_row
        if diff_rows > 0:
            sys.stdout.write(f"\x1b[{diff_rows}B")
        sys.stdout.write("\n")
        sys.stdout.flush()

    def _handle_arrow(self, seq: str) -> None:
        actions = {
            "\x1b[A": self._arrow_up,
            "\x1b[B": self._arrow_down,
            "\x1b[C": self._arrow_right,
            "\x1b[D": self._arrow_left,
        }
        action = actions.get(seq)
        if action:
            action()

    def _arrow_up(self) -> None:
        if self.cursor_row > 0:
            self.cursor_row -= 1
            self.cursor_col = min(self.cursor_col, len(self.lines[self.cursor_row]))

    def _arrow_down(self) -> None:
        if self.cursor_row < len(self.lines) - 1:
            self.cursor_row += 1
            self.cursor_col = min(self.cursor_col, len(self.lines[self.cursor_row]))

    def _arrow_right(self) -> None:
        if self.cursor_col < len(self.lines[self.cursor_row]):
            self.cursor_col += 1
        elif self.cursor_row < len(self.lines) - 1:
            self.cursor_row += 1
            self.cursor_col = 0

    def _arrow_left(self) -> None:
        if self.cursor_col > 0:
            self.cursor_col -= 1
        elif self.cursor_row > 0:
            self.cursor_row -= 1
            self.cursor_col = len(self.lines[self.cursor_row])

    def _handle_newline(self) -> None:
        left = self.lines[self.cursor_row][:self.cursor_col]
        right = self.lines[self.cursor_row][self.cursor_col:]
        self.lines[self.cursor_row] = left
        self.lines.insert(self.cursor_row + 1, right)
        self.cursor_row += 1
        self.cursor_col = 0
        self.has_typed = True

    def _handle_backspace(self) -> None:
        if self.cursor_col > 0:
            row_text = self.lines[self.cursor_row]
            self.lines[self.cursor_row] = row_text[:self.cursor_col - 1] + row_text[self.cursor_col:]
            self.cursor_col -= 1
            self.has_typed = True
        elif self.cursor_row > 0:
            prev_len = len(self.lines[self.cursor_row - 1])
            self.lines[self.cursor_row - 1] += self.lines[self.cursor_row]
            self.lines.pop(self.cursor_row)
            self.cursor_row -= 1
            self.cursor_col = prev_len
            self.has_typed = True

    def _handle_text(self, seq: str) -> None:
        if seq.startswith("\x1b"):
            return
        for c in seq:
            self._insert_char(c)
        self.has_typed = True

    def _insert_char(self, c: str) -> None:
        if c in ("\n", "\r"):
            self._handle_newline()
        elif ord(c) >= 32 or c == "\t":
            row_text = self.lines[self.cursor_row]
            self.lines[self.cursor_row] = row_text[:self.cursor_col] + c + row_text[self.cursor_col:]
            self.cursor_col += 1

    def _render(self) -> None:
        if self.last_rendered_lines_count > 0:
            self._move_to_start()
        self._print_lines()
        self._position_cursor()
        self.last_rendered_lines_count = len(self.lines)

    def _print_lines(self) -> None:
        sys.stdout.write(self.prompt + self.lines[0] + "\n")
        for line in self.lines[1:]:
            sys.stdout.write(line + "\n")

    def _position_cursor(self) -> None:
        diff_rows = len(self.lines) - self.cursor_row
        if diff_rows > 0:
            sys.stdout.write(f"\x1b[{diff_rows}A")
        sys.stdout.write("\r")
        self._move_cursor_to_col()
        sys.stdout.flush()

    def _move_to_start(self) -> None:
        if self.last_rendered_lines_count > 1:
            sys.stdout.write(f"\x1b[{self.last_rendered_lines_count - 1}A")
        sys.stdout.write("\r")
        sys.stdout.write("\x1b[J")

    def _move_cursor_to_col(self) -> None:
        col_offset = (len(self.prompt) + self.cursor_col) if self.cursor_row == 0 else self.cursor_col
        if col_offset > 0:
            sys.stdout.write(f"\x1b[{col_offset}C")


def input_with_timeout(prompt: str, timeout: float = 10.0) -> str | None:
    try:
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
    except (termios.error, OSError, AttributeError, ValueError):
        return _fallback_input(prompt, timeout)

    try:
        new_settings = termios.tcgetattr(fd)
        new_settings[3] = new_settings[3] & ~termios.ICANON & ~termios.ECHO
        termios.tcsetattr(fd, termios.TCSADRAIN, new_settings)
        return MultilineInput(prompt, timeout).read_interactive()
    finally:
        try:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        except (termios.error, OSError):
            pass


@app.command(name="name")
def create_name(
    review: bool = typer.Option(
        False, "--review", "-rev", help="Run code review too"
    ),
    ai: str | None = typer.Option(None, "--ai", help="Override AI provider"),
    prompt: str | None = typer.Option(
        None, "--prompt", help="Override prompt name"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v", help="Verbose output"
    ),
    copy: bool = typer.Option(
        True, "--copy/--no-copy", help="Automatically copy generated commit command to clipboard"
    ),
) -> None:
    factory = AdapterFactory()
    git_port = factory.create_git_port()
    config_port = factory.create_config_port()

    if not git_port.is_git_repository():
        print_error("Not a git repository")
        raise typer.Exit(code=1)

    user_desc = input_with_timeout("❓ Describe the purpose of the changes (optional): ", 15.0)

    llm_port = factory.create_llm_port()
    prompt_port = factory.create_prompt_port()

    use_case = CreateCommitNameUseCase(
        git_port=git_port,
        llm_port=llm_port,
        prompt_port=prompt_port,
        config_port=config_port,
    )

    req = CreateCommitNameRequest(
        user_description=user_desc,
        ai_override=ai,
        prompt_override=prompt,
        with_review=review,
    )

    try:
        res = use_case.execute(req)
        print_llm_response(res)

        if copy and res.content != "There were no changes in Git, so there’s nothing to commit 😊":
            def copy_to_clipboard(text: str) -> bool:
                if shutil.which("wl-copy"):
                    try:
                        subprocess.run(["wl-copy"], input=text.encode("utf-8"), check=True)
                        return True
                    except Exception:
                        pass
                if shutil.which("xclip"):
                    try:
                        subprocess.run(["xclip", "-selection", "clipboard"], input=text.encode("utf-8"), check=True)
                        return True
                    except Exception:
                        pass
                if shutil.which("xsel"):
                    try:
                        subprocess.run(["xsel", "-clipboard", "-input"], input=text.encode("utf-8"), check=True)
                        return True
                    except Exception:
                        pass
                if shutil.which("pbcopy"):
                    try:
                        subprocess.run(["pbcopy"], input=text.encode("utf-8"), check=True)
                        return True
                    except Exception:
                        pass
                return False

            if copy_to_clipboard(res.content):
                Console().print("[bold green]📋 Commit command copied to clipboard![/bold green]\n")
    except Exception as e:
        print_error(str(e))
        raise typer.Exit(code=1) from e
