# Repo coverage (2026-11-30)
Every repo in ~/handoffs/PRODUCT-MAP.md and TZ-UPGRADE-PLAN.md. Licences are SEEN only where TZ-UPGRADE-PLAN says so; others are from the pasted guides and unverified (re-check LICENSE + commit before copying). Status: has = TZ already covers it; added = built in this branch; partial; skipped = reason in note. Bucket: COPY (MIT/Apache/BSD with NOTICE), CLEAN-ROOM (BUSL/Elastic/AGPL/NC/unlicensed), STUDY (read, learn only), SKIP.

| Repo | Licence | bucket | TZ status | Where / reason |
|---|---|---|---|---|
| rtk-ai/rtk | Apache-2.0 root; engine/proxy BUSL-1.1 | COPY CLI / CLEAN-ROOM engine | has (idea) | output filters: bin/tzcrush.py, tzout.py; engine never used; more filter coverage = build-brief item 3(6) |
| JuliusBrussee/caveman | Apache-2.0 from 3.0 (older BUSL) | COPY 3.x text, name is trademark | has (idea) | terse-reply rules in LEAN (bin/tz-start.py); no text copied |
| mksglu/context-mode | Elastic-2.0 | CLEAN-ROOM | has (clean-room) | bin/tzsandbox.py, tzout.py store+recall big outputs; NOTICE lists it as not copied |
| DietrichGebert/ponytail | MIT | COPY | added | write-less rules in LEAN, tzdebt.py, NEW `tz level` intensity levels |
| thedotmack/claude-mem | Apache-2.0 core | COPY open parts | has (idea) | tzmem.py/tzmemsearch.py SQLite FTS memory, tzfit.py budget idea; own code |
| upstash/context7 | MIT; closed backend | COPY client, backend risk | partial | `tz doc` (bin/tzdoc.py); no hard dependency on their API |
| jarrodwatts/claude-hud | MIT | COPY (watch --extra-cmd) | has (own) | bin/tzline.py statusline; nothing copied; skip: no saving |
| sybil-solutions/skill-distill | MIT | COPY | skipped | offline skill packer; skill token count already handled by skill packs on/off |
| google/elephant-goldfish-model | Apache-2.0; weights licence unknown | COPY code/ideas | skipped | reviewer-pattern only; reviewer agent type exists; weights not used |
| mattpocock/skills | MIT | COPY | has (idea) | skills/tz-craft wording; tzbuild.py reuse checks |
| obra/superpowers | MIT; telemetry ping | COPY, strip telemetry | has (idea) | tz-craft, tzclaim.py false-done; no telemetry code taken |
| udaysharmadev/Gravitas | MIT | COPY | skipped | no distinct feature TZ lacks found; not read in depth |
| openai/codex-plugin-cc | Apache-2.0 + NOTICE | COPY w/ NOTICE | has (installed) | codex plugin runs beside TZ; `tz worker` supports codex; nothing copied |
| affaan-m/ECC (everything-claude-code) | MIT | COPY | has (idea) | tzbudget.py response-depth table (NOTICE) |
| anthropics/claude-plugins-official: claude-code-setup | Apache-2.0 | COPY w/ NOTICE | has | skills/tz-setup-tips |
| anthropics/claude-plugins-official: hookify | Apache-2.0 | COPY (not copied) | added | `tz hookify` clean-room (docs/HOOKIFY-RALPH-CHECK.md) |
| anthropics/claude-plugins-official: ralph-loop | Apache-2.0 | COPY (not copied) | added | `tz ralph` clean-room, bounded |
| NVIDIA/skillspector | Apache-2.0 | COPY (Studio) | partial | Core uses it as an external scan in bin/tzupdate.py; Studio owns the rest |
| NVIDIA/SkillEvaluator | Apache-2.0; NOTICE unread | COPY (Studio) after reading NOTICE | skipped (Core) | Studio quality gate |
| cloudflare/security-audit-skill | MIT | COPY (Studio) | partial | pre-release audit ideas in tzbuild.py/tzcap.py `tz audit`; full skill is Studio |
| Stageshow (benjitaylor) | MIT (c) 2026 Benji Taylor; brand icon kits carry own licences | COPY | skipped (Core) | faux-UI tool for Studio/WebSutra; installed skill exists |
| Claude Code Setup / 27-item security checklist | Apache-2.0 / own text | - | has | tz-setup-tips; `tz security`/`tz audit` (tzcap.py) |
| Hallmark, Taste Skill, Impeccable, 21st MCP, awesome-design-md, Modern Web Guidance, Anatomy, Emil Kowalski skills | licences not verified | STUDY | skipped (Core) | design pipeline = TZ Studio / WebSutra |
| Playwright MCP / Agent Browser | not verified | STUDY | skipped (Core) | browser check = Studio; avoid run-code |
| Superpowers, Matt Pocock skills, spec-kit, BMAD, CCPM (Studio list) | MIT mostly, not all verified | STUDY | partial | tzspec.py (spec-kit idea), tz-craft; rest Studio |
| Claude Code advisor docs | docs | n/a | has | advisor rule in LEAN; NEW tz-delegate skill |
| ffmpeg-skill, HyperFrames, huashu-design, OmniVoice, Earshot, Humanizer, rea-video | mixed, unverified | STUDY | skipped (Core) | EditSutra only |
| Lemo-Opuscar (docs NC), onetake (NC), neonclipping (AGPL), gbro-collage-broll (paid), Content Principles (none) | NC / AGPL / paid / unlicensed | CLEAN-ROOM | skipped | learn only, EditSutra |
| Unslop (CC-BY) | CC-BY | STUDY (attribution if used) | skipped | WebSutra |
| PinWright, Epic UE skills, blendrelay-mcp, TRELLIS, Hunyuan3D-2/World, Audio2Face-3D, adpf-unreal-plugin, awesome-gamedev-agent-skills | mixed (TRELLIS weights unchecked, Hunyuan prototype only) | STUDY | skipped | Rudra game, not Core |
| Career Ops, li-*/ig-* skills | unverified | STUDY | skipped | CV/LinkedIn, not Core |
| Claude HUD / gstack / Context Mode / caveman names (guesses from names) | unverified | - | see rows above | PRODUCT-MAP marks them unverified |
| SKIP list: FreeLLMAPI, OmniRoute, Strata, Obscura, Scrapling, Agent-Reach, last30days cookies mode, Sellbird, fewchat | not for any product | SKIP | skipped | keys/cookies/70GB local or unclear risk |
| AGPL apps (AppFlowy, Cap, voicestudio); unlicensed (supabase-plugin, developer-portfolios, content-principles) | AGPL / none | SKIP | skipped | never copy |
