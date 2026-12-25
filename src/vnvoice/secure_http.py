"""Verified HTTPS with system and public CA roots; never disable verification."""
import ssl
import urllib.request
import urllib.error
import os


def verified_context():
    context = ssl.create_default_context()
    import certifi
    context.load_verify_locations(cafile=certifi.where())
    extra = os.environ.get('VNVOICE_CA_BUNDLE')
    if extra:
        context.load_verify_locations(cafile=extra)
    return context


def urlopen(request, *args, **kwargs):
    kwargs['context'] = verified_context()
    try:
        return urllib.request.urlopen(request, *args, **kwargs)
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, ssl.SSLCertVerificationError):
            raise RuntimeError('Không xác minh được chứng chỉ HTTPS. Kiểm tra ngày giờ Windows, Windows Update và chứng chỉ gốc của proxy/antivirus. Nếu mạng nội bộ dùng CA riêng, đặt VNVOICE_CA_BUNDLE tới file PEM CA được quản trị viên cung cấp. Không tắt xác minh SSL.') from exc
        raise
