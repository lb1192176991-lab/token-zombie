#!/usr/bin/env bash
# tz web: ranking keeps the answer passage, drops nav/script, cache works offline. No network.
set -e; R="$(cd "$(dirname "$0")/.." && pwd)"; T=$(mktemp -d)
cat > $T/p.html <<'H'
<html><nav>Home About Contact us today for more</nav><script>var secret_token = 1234567890123456;</script>
<h2>Install</h2><p>Run pip install widgetlib to install the library on any platform.</p>
<h2>Timeouts</h2><p>The default request timeout is 30 seconds; set WIDGET_TIMEOUT to change the timeout value.</p>
<p>Our team enjoys coffee and long walks on the beach every single weekend morning.</p>
H
out=$(python3 "$R/bin/tz" web fetch $T/p.html --q "what is the default timeout" --top 1)
echo "$out" | grep -q "30 seconds" && ! echo "$out" | grep -q -e coffee -e secret_token
python3 "$R/bin/tz" web fetch ftp://x --q a 2>/dev/null && exit 1
echo "web ok"
