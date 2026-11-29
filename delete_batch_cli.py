"""Local delete-batch protocol. Launch with -I -B and send JSON objects on stdin."""
import json
from pathlib import Path
import sqlite3
import sys
from contextlib import contextmanager


@contextmanager
def input_mode(stream):
    # A Mac PTY in canonical mode truncates long observations before Python
    # sees them. Accept whole JSON lines and keep private source text off echo.
    if sys.platform == 'win32' or not stream.isatty():
        yield
        return
    import termios
    descriptor = stream.fileno()
    saved = termios.tcgetattr(descriptor)
    mode = termios.tcgetattr(descriptor)
    mode[3] &= ~(termios.ICANON | termios.ECHO | termios.ECHONL)
    mode[6][termios.VMIN] = 1
    mode[6][termios.VTIME] = 0
    termios.tcsetattr(descriptor, termios.TCSANOW, mode)
    try:
        yield
    finally:
        termios.tcsetattr(descriptor, termios.TCSANOW, saved)


def main():
    if len(sys.argv) != 1 or not sys.flags.isolated or not sys.dont_write_bytecode:
        print('Run python3 -I -B with the absolute path to delete_batch_cli.py and no other arguments.', file=sys.stderr)
        return 2
    # Isolated Python ignores the caller's current directory and PYTHONPATH.
    # Import RES modules only from the same kit as this entry point.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from deletion_batch import dispatch
    from server import MAX_BODY, data_directory, strict_json
    from samples import SampleError

    stream = sys.stdin.buffer
    with input_mode(stream):
        if stream.isatty():
            print('{"ready":true}', flush=True)
        while True:
            line = stream.readline(MAX_BODY + 1)
            if not line:
                return 0
            if len(line) > MAX_BODY:
                print('{"ok":false,"error":"Batch input exceeds 2 MiB."}', flush=True)
                return 1
            try:
                packet = strict_json(line)
                if packet == {'op': 'close'}:
                    print('{"ok":true,"closed":true}', flush=True)
                    return 0
                result = dispatch(data_directory(), packet)
                response = {'ok': True, 'result': result}
            except (ValueError, TypeError, LookupError, OSError, sqlite3.Error, SampleError, RecursionError) as error:
                response = {'ok': False, 'error': str(error)}
            print(json.dumps(response, ensure_ascii=True), flush=True)


if __name__ == '__main__':
    raise SystemExit(main())
