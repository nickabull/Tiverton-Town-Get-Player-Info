"""Keep verified league scorers intact in both published data formats."""
from collections import Counter
import json
from pathlib import Path
import sys

from apply_verified_reports import club_key

BASE = Path(__file__).resolve().parent


def fixture_key(fixture):
    return fixture['date'], fixture.get('venue'), club_key(fixture.get('opponent'))


def goal_counts(fixture):
    counts = Counter()
    for player in fixture.get('starterDetails', []) + fixture.get('subDetails', []):
        count = int(player.get('goalCount') or 0)
        if count:
            name = player['name'].strip().casefold().replace('louis slough', 'louie slough')
            counts[name] += count
    return counts


def validate(published, verified):
    for record in verified['fixtures']:
        key = fixture_key(record)
        matches = [f for f in published['fixtures'] if fixture_key(f) == key]
        if len(matches) != 1 or matches[0].get('result') != record['result'] or goal_counts(matches[0]) != goal_counts(record):
            raise ValueError(f'{record["date"]} v {record["opponent"]}: published scorers or score differ from verified record')


def main():
    json_feed = json.loads((BASE / 'data.json').read_text(encoding='utf-8-sig'))
    js_text = (BASE / 'data.js').read_text(encoding='utf-8-sig').strip()
    prefix = 'window.TIVVY_DATA = '
    if not js_text.startswith(prefix) or not js_text.endswith(';'):
        raise ValueError('Unexpected data.js format')
    js_feed = json.loads(js_text[len(prefix):-1])
    verified = json.loads((BASE / 'verified-match-reports.json').read_text(encoding='utf-8-sig'))
    validate(json_feed, verified)
    validate(js_feed, verified)
    if [(fixture_key(f), f.get('result'), goal_counts(f)) for f in json_feed['fixtures']] != [(fixture_key(f), f.get('result'), goal_counts(f)) for f in js_feed['fixtures']]:
        raise ValueError('The JSON and JavaScript feeds disagree on fixtures, scores or scorers')
    print(f'Both player feeds preserve scorers for {len(verified["fixtures"])} verified matches.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError) as error:
        sys.exit(str(error))
