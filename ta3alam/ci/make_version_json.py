"""Writes version.json, the file every release carries as an asset.

The app reads https://github.com/<repo>/releases/latest/download/version.json
instead of calling the GitHub REST API, which only allows 60 requests per hour
per IP address and answered 403 on the emulator.

Usage: python3 make_version_json.py <version> <owner/repo> <commit-sha> [notes-file]

With a notes file (ta3alam/RELEASE_NOTES.md) the app's update screen shows the
Arabic notes written for this release instead of the raw commit line.
"""
import datetime
import json
import os
import sys


def main() -> int:
    version, repo, sha = sys.argv[1], sys.argv[2], sys.argv[3]
    # The Arabic notes the update screen shows come from ta3alam/RELEASE_NOTES.md
    # next to this script (or from an explicit 4th argument). They are updated in
    # the same commit as the feature, so the phone shows real words, not a SHA.
    notes_path = sys.argv[4] if len(sys.argv) > 4 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), '..', 'RELEASE_NOTES.md')
    notes = ''
    try:
        with open(notes_path, encoding='utf-8') as fh:
            notes = ' '.join(line.strip() for line in fh if line.strip())
    except OSError:
        notes = ''
    if not notes:
        notes = 'Build from commit ' + sha
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    print(json.dumps({
        'version': version,
        'tag': 'ta3alam-v' + version,
        'apk_url': 'https://github.com/%s/releases/download/ta3alam-v%s/TA3ALAM-%s.apk'
                   % (repo, version, version),
        'notes': notes,
        'published_at': stamp.isoformat().replace('+00:00', 'Z'),
    }, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
