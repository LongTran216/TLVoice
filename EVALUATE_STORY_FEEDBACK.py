"""Read-only evaluation of a user-exported attribution ZIP; no network."""
import argparse
import json
import zipfile
from dataclasses import asdict
from vnvoice.character_director import parse_story
from vnvoice.story_adaptive import evaluate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('feedback_zip')
    args = parser.parse_args()
    with zipfile.ZipFile(args.feedback_zip) as z:
        for name in ('source.txt', 'attribution.json'):
            if z.namelist().count(name) != 1 or z.getinfo(name).file_size > 64 * 1024 * 1024:
                raise ValueError('Invalid or oversized feedback entry')
        source = z.read('source.txt').decode('utf-8')
        payload = json.loads(z.read('attribution.json'))
    result = evaluate(source, parse_story(source), payload)
    print(json.dumps(dict(asdict(result), precision=result.precision, coverage=result.coverage), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
