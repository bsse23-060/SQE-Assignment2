import os
import pytest
from edenrobe_qa.config import Settings

@pytest.mark.parametrize('value',['nan','inf','-inf','0','-1'])
def test_timeout_rejects_non_finite_or_non_positive(tmp_path,monkeypatch,value):
    monkeypatch.delenv('EXPLICIT_WAIT_SECONDS',raising=False)
    env=tmp_path/'settings.env'
    env.write_text(f'EXPLICIT_WAIT_SECONDS={value}\n',encoding='utf-8')
    with pytest.raises(ValueError,match='finite and positive'):
        Settings.load(env)

def test_settings_files_do_not_leak_permission_into_other_loads(tmp_path,monkeypatch):
    for key in ('ALLOW_LIVE_EXECUTION','TERMS_REVIEWED'):
        monkeypatch.delenv(key,raising=False)
    enabled=tmp_path/'enabled.env'; enabled.write_text('ALLOW_LIVE_EXECUTION=true\nTERMS_REVIEWED=true\n')
    disabled=tmp_path/'disabled.env'; disabled.write_text('ALLOW_LIVE_EXECUTION=false\nTERMS_REVIEWED=false\n')
    assert Settings.load(enabled).permission_granted
    assert not Settings.load(disabled).permission_granted
    assert not Settings.load(disabled).terms_reviewed
    assert 'ALLOW_LIVE_EXECUTION' not in os.environ
    assert 'TERMS_REVIEWED' not in os.environ
