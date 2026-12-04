import type { Register } from 'claude-code'

const INSTRUCTIONS_FILE = /[\\/]\.claude[\\/]compact-instructions[\\/][^\\/]+\.md$/

export const register: Register = on => {
  let isPending = false

  on('tool.call', { tool: 'Write' }, async ($, e, next) => {
    const ran = await next(e)
    const isWritten = ran.deny === undefined && ran.isError !== true

    if (isWritten && e.agentId === undefined && INSTRUCTIONS_FILE.test(e.file_path)) {
      isPending = true
    }

    return ran
  }).catch(($, e, next) => next(e))

  on('session.state', async ($, e, next) => {
    const result = await next(e)

    if (e.status !== 'idle' || !isPending) return result

    isPending = false
    void $.command.run({ command: 'compact' }).catch(error => {
      $.ui.toast(`compact-after-prepare: /compact could not be sent (${String(error)}). Run /compact by hand.`)
    })

    return result
  })
}
