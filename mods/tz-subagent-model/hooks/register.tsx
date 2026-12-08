import type { Register } from 'claude-code'

// Mirrors EASY_RE / HARD_RE in bin/tzroute.py (tests/v21/test_p2_routing.py checks they match).
const EASY = /\b(find|search|grep|list|count|locate|rename|summari[sz]e|show|where)\b/i
const HARD = /\b(architect|security|migrat|refactor|debug|design|race condition|implement)\b/i

// Explore subagents always run on Haiku; other short, easy subagent tasks too. A model named by the caller is kept.
export const register: Register = on => {
  on('agent.spawn', async ($, e, next) => {
    const text: string = e.prompt ?? ''
    const easy = e.subagentType === 'Explore' || (text.length <= 300 && EASY.test(text) && !HARD.test(text))
    if (easy && !e.model) {
      try { return await next({ ...e, model: 'haiku' }) } catch {}
    }
    return next(e)
  })
}
