import ssl
import urllib.error
import pytest
from vnvoice import secure_http as h


def test_verified_context():
    ctx=h.verified_context()
    assert ctx.verify_mode == ssl.CERT_REQUIRED
    assert ctx.check_hostname
    assert ctx.get_ca_certs()


def test_certificate_failure(monkeypatch):
    def fail(*a, **kw):
        assert kw['context'].check_hostname
        raise urllib.error.URLError(ssl.SSLCertVerificationError('bad certificate'))
    monkeypatch.setattr(h.urllib.request,'urlopen',fail)
    with pytest.raises(RuntimeError, match='VNVOICE_CA_BUNDLE'):
        h.urlopen('https://example.com')


def test_http_error_preserved(monkeypatch):
    def fail(*a, **kw):
        raise urllib.error.HTTPError('https://example.com',416,'range',{},None)
    monkeypatch.setattr(h.urllib.request,'urlopen',fail)
    with pytest.raises(urllib.error.HTTPError):
        h.urlopen('https://example.com')
