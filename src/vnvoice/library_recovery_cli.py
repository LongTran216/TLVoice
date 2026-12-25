"""Inspect or recover a pending voice migration; never delete original audio."""
import argparse
import json
from . import db
from .library_transaction import library_lock, recover_locked, _schema


def main(argv=None):
    parser = argparse.ArgumentParser(description='Phục hồi giao dịch chuyển thư viện giọng VNVoice')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--recover', action='store_true', help='Thử phục hồi theo nhật ký')
    group.add_argument('--keep-current-settings', action='store_true', help='Phục hồi, giữ cài đặt hiện tại nếu có xung đột')
    args = parser.parse_args(argv)
    db.init_db()
    try:
        with library_lock():
            if args.recover or args.keep_current_settings:
                print('Số giao dịch đã phục hồi:', recover_locked(keep_current=args.keep_current_settings))
            else:
                with db.connect() as conn:
                    _schema(conn)
                    rows = list(conn.execute('SELECT id,state,payload FROM voice_copy_intent'))
                print('Số giao dịch còn lại:', len(rows))
                for ident, state, payload in rows:
                    intent = json.loads(payload)
                    print(ident, state, intent['destination'], '·', len(intent['files']), 'tệp')
                if rows:
                    print('Dùng --recover để thử lại. Không xóa nguồn hoặc ghi đè cài đặt xung đột.')
        return 0
    except Exception as exc:
        print('Chưa thể phục hồi:', exc)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
