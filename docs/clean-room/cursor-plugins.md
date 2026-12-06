# Spec: ideas from cursor/plugins (clean-room)
Source: public repo description only (github.com/cursor/plugins, no licence reported 2026-12-06). No code read or copied.
Idea 1, deslop: after an agent edit, review the diff and remove filler:
  needless comments, over-defensive checks, style that differs from the file.
Idea 2, create-verification: for a new feature, write a check first
  (a command that fails now and passes when the feature works), then build.
Fit with TZ: matches tz-prove-the-work and review-loop. Write our own wording.
Decision: idea-only; any implementation is written from this spec.
