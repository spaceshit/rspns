import os
from pathlib import Path
import subprocess
import sys

import pytest

from rspns import Summarizer


def run_cli(tmp_path, *args):
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")}
    return subprocess.run([sys.executable, "-m", "rspns", *map(str, args)],
                          cwd=tmp_path, env=env, capture_output=True)


@pytest.mark.parametrize('suffix,source,fmt', [
    ('.html', '<style>p{color:red}</style><p>Hello</p><a href="/go">Vai è</a>', 'html'),
    ('.JS', 'function save() { return fetch("/api"); }', 'javascript'),
    ('.json', '{ "ok": true }', 'json'),
    ('.xml', '<root>\n  <item id="1"/>\n</root>', 'xml'),
    ('.unknown', '{ "ok": true }', 'auto'),
    ('.html', '', 'html'),
])
def test_cli_prints_only_summary(tmp_path, suffix, source, fmt):
    path = tmp_path / ('input file' + suffix)
    path.write_bytes(source.encode())
    result = run_cli(tmp_path, path)
    assert result.returncode == 0
    expected = Summarizer().summarize_result(source, content_type=fmt)
    assert result.stdout == expected.content.encode()
    assert result.stderr == ''.join(f'rspns: warning: {w}\n' for w in expected.warnings).encode()
    assert path.read_bytes() == source.encode()


@pytest.mark.parametrize('kind', ['missing', 'directory', 'binary'])
def test_cli_errors_are_on_stderr(tmp_path, kind):
    path = tmp_path / 'input.js'
    if kind == 'directory':
        path.mkdir()
    elif kind == 'binary':
        path.write_bytes(b'\x00\xff')
    result = run_cli(tmp_path, path)
    assert result.returncode == 1
    assert result.stdout == b''
    assert b'rspns:' in result.stderr and b'Traceback' not in result.stderr


def test_cli_parse_warning_does_not_contaminate_output(tmp_path):
    path = tmp_path / 'bad.js'
    path.write_bytes(b'function broken( {')
    result = run_cli(tmp_path, path)
    assert result.returncode == 0
    assert result.stdout == path.read_bytes()
    assert b'warning:' in result.stderr


def test_cli_analysis_mode(tmp_path):
    path = tmp_path / 'bundle.js'
    path.write_text('const modules={1:function(e,t){lib.jquery;lib.ajaxSettings;'
                    'lib.Deferred;lib.Callbacks;lib.pushStack;},2:function(){fetch("/api")}};')
    conservative = run_cli(tmp_path, path)
    analysis = run_cli(tmp_path, path, '--js-mode', 'analysis')
    assert conservative.returncode == analysis.returncode == 0
    assert b'lib.jquery' in conservative.stdout
    assert b'rspns: omitted jQuery' in analysis.stdout
    assert b'fetch("/api")' in analysis.stdout
    assert b'not execution' in analysis.stderr


def test_cli_usage(tmp_path):
    assert run_cli(tmp_path).returncode == 2
    result = run_cli(tmp_path, '--help')
    assert result.returncode == 0 and b'--js-mode' in result.stdout
