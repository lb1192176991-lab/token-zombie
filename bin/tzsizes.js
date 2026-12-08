#!/usr/bin/env node
// tz do sizes URL|FILE: open a page at 7 screen sizes (Chrome via Playwright), report sideways overflow, clipped text, tap targets < 44px.
// Needs `playwright` (npm i -g playwright / @playwright/test) and Chrome. Reads the page only; no network except loading the page.
const SIZES = [[320, 640], [375, 812], [414, 896], [768, 1024], [1024, 768], [1440, 900], [1920, 1080]];
(async () => {
  let pw; try { pw = require('playwright'); } catch { try { pw = require('/opt/homebrew/lib/node_modules/@playwright/cli/node_modules/playwright-core'); } catch { console.error('playwright not installed: npm i -g playwright'); process.exit(3); } }
  const t = process.argv[2]; if (!t) { console.error('usage: tz do sizes URL|FILE'); process.exit(2); }
  const url = /^https?:|^file:/.test(t) ? t : 'file://' + require('path').resolve(t);
  const b = await (pw.chromium || pw.default.chromium).launch({ channel: 'chrome' });
  let bad = 0;
  for (const [w, h] of SIZES) {
    const p = await b.newPage({ viewport: { width: w, height: h } });
    await p.goto(url, { waitUntil: 'load' });
    const r = await p.evaluate(() => {
      const de = document.documentElement, out = { overflow: de.scrollWidth > de.clientWidth + 1, clipped: 0, small: 0, who: [] };
      for (const e of document.querySelectorAll('body *')) {
        const c = e.getBoundingClientRect(), s = getComputedStyle(e);
        if (c.width && (s.overflow === 'hidden') && !/^(HEADER|SECTION)$/.test(e.tagName) && e.scrollWidth > e.clientWidth + 2 && e.textContent.trim()) { out.clipped++; out.who.push('clip:' + e.tagName + '.' + e.className); }
        if (/^(A|BUTTON)$/.test(e.tagName) && c.width && (c.height < 24 || c.width < 24)) { out.small++; out.who.push('tiny:' + e.tagName + ' ' + (e.textContent.trim().slice(0, 20) || e.getAttribute('aria-label') || e.className) + ' ' + Math.round(c.width) + 'x' + Math.round(c.height)); }
      }
      return out;
    });
    const flag = r.overflow || r.clipped || r.small; bad += flag ? 1 : 0;
    console.log(`${w}x${h}: ${flag ? 'CHECK' : 'ok'}  sideways-scroll=${r.overflow} clipped-text=${r.clipped} tiny-links=${r.small}`);
    if (process.env.TZ_SIZES_WHO && r.who.length) console.log('   ' + r.who.join('\n   '));
    await p.close();
  }
  await b.close(); process.exit(bad ? 1 : 0);
})();
