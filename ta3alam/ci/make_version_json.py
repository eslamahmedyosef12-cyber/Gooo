"""Writes version.json, the file every release carries as an asset.

The app reads https://github.com/<repo>/releases/latest/download/version.json
instead of calling the GitHub REST API, which only allows 60 requests per hour
per IP address and answered 403 on the emulator.

Usage: python3 make_version_json.py <version> <owner/repo> <commit-sha>
"""
import datetime
import json
import sys


def main() -> int:
    version, repo, sha = sys.argv[1], sys.argv[2], sys.argv[3]
    stamp = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    print(json.dumps({
        'version': version,
        'tag': 'ta3alam-v' + version,
        'apk_url': 'https://github.com/%s/releases/download/ta3alam-v%s/TA3ALAM-%s.apk'
                   % (repo, version, version),
        'notes': 'Build from commit ' + sha,
        'published_at': stamp.isoformat().replace('+00:00', 'Z'),
    }, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
