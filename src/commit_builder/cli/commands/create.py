import select
import shutil
import subprocess
import sys
import termios
import time

from rich.console import Console

import typer

from commit_builder.application import (
    CreateCommitNameRequest,
    CreateCommitNameUseCase,
)
from commit_builder.cli.formatters import print_error, print_llm_response
from commit_builder.infrastructure.factories import AdapterFactory

app = typer.Typer(help="Generate commit naming and options")


def input_with_timeout(prompt: str, timeout: float = 10.0) -> str | None:
    print(prompt, end="", flush=True)
    try:
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
    except (termios.error, OSError, AttributeError, ValueError):
        # Fallback when stdin is not a TTY (e.g. in non-interactive tests/environments)
        try:
            rlist, _, _ = select.select([sys.stdin], [], [], timeout)
            if rlist:
                return sys.stdin.readline().strip()
        except (OSError, ValueError, AttributeError):
            return sys.stdin.readline().strip()
        print("\n⚠️ Timeout reached. Proceeding...")
        return None

    try:
        # Disable canonical mode (ICANON) and echo (ECHO)
        new_settings = termios.tcgetattr(fd)
        new_settings[3] = new_settings[3] & ~termios.ICANON & ~termios.ECHO
        termios.tcsetattr(fd, termios.TCSADRAIN, new_settings)

        input_buffer: list[str] = []
        start_time = time.time()
        has_typed = False

        while True:
            if not has_typed:
                elapsed = time.time() - start_time
                remaining = timeout - elapsed
                if remaining <= 0:
                    print("\n⚠️ Timeout reached. Proceeding...")
                    return None
            else:
                remaining = None

            rlist, _, _ = select.select([sys.stdin], [], [], remaining if remaining is not None else 0.1)

            if rlist:
                char = sys.stdin.read(1)
                if not char:
                    break

                # Enter key
                if char in ("\n", "\r"):
                    sys.stdout.write("\n")
                    sys.stdout.flush()
                    break

                # Backspace
                elif char in ("\x7f", "\x08"):
                    if input_buffer:
                        input_buffer.pop()
                        sys.stdout.write("\b \b")
                        sys.stdout.flush()

                # Ignore other control/escape sequences
                elif ord(char) < 32 and char not in ("\t",):
                    continue

                else:
                    input_buffer.append(char)
                    sys.stdout.write(char)
                    sys.stdout.flush()
                    has_typed = True

    finally:
        try:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        except (termios.error, OSError):
            pass

    val = "".join(input_buffer).strip()
    return val if val else None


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

    user_desc = input_with_timeout("❓ Describe the purpose of the changes (optional): ", 10.0)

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
