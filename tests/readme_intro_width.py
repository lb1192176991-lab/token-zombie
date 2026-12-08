# Exit 1 when a line of the centred README intro (between </h3> and </p>) is longer than 100 visible characters:
# GitHub then wraps it and the intro shows as 3 lines (seen 2026-12-08).
import re, sys
intro = open(sys.argv[1], encoding='utf-8').read().split('</h3>', 1)[1].split('</p>', 1)[0]
long = [l for l in intro.splitlines() if len(re.sub(r'<[^>]+>', '', l).strip()) > 100]
print('\n'.join(long)); sys.exit(1 if long else 0)
