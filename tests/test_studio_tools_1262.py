import pytest
from vnvoice import studio_tools_cli as cli

def test_inspect_does_not_download(tmp_path):
    result=cli.inspect(tmp_path)
    assert len(result['whisper']) >= 5
    assert result['vieneu']['validated'] is False

def test_benchmark_invalid_duration():
    with pytest.raises(ValueError): cli.benchmark(seconds=0)

def test_benchmark_invalid_size():
    with pytest.raises(ValueError): cli.benchmark(size='1024x1024')

def test_hf_repo_requires_exact_identifier(tmp_path):
    with pytest.raises(ValueError): cli.install_hf('../bad',tmp_path)

def test_cli_check(tmp_path,capsys):
    assert cli.main(['--root',str(tmp_path),'check']) == 0
    assert 'whisper' in capsys.readouterr().out
