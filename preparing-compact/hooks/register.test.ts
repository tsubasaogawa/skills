import { expect, test } from 'claude-code/testing'

const PATH = 'C:\\vault\\.claude\\compact-instructions\\s1.md'

const settle = async () => {
  for (let i = 0; i < 50; i++) await Promise.resolve()
}

test('runs /compact once the session is idle after the instructions are written', async ($, on) => {
  const commands: string[] = []

  on('tool.call', () => ({ result: {} }))
  on('command.run', (_, e) => {
    commands.push(`${e.command}:${e.args}`)
    return { text: '' }
  })
  on('session.state', (_, e) => ({ status: e.status }))

  await $.tool.call({ tool: 'Write', file_path: PATH, content: 'keep the plan' })
  await $.session.state({ status: 'busy' })
  expect(commands).toEqual([])

  await $.session.state({ status: 'idle' })
  await settle()
  expect(commands).toEqual(['compact:'])

  await $.session.state({ status: 'busy' })
  await $.session.state({ status: 'idle' })
  await settle()
  expect(commands).toHaveLength(1)
})

test('ignores other files and subagent writes', async ($, on) => {
  const commands: string[] = []

  on('tool.call', () => ({ result: {} }))
  on('command.run', (_, e) => {
    commands.push(e.command)
    return { text: '' }
  })
  on('session.state', (_, e) => ({ status: e.status }))

  await $.tool.call({ tool: 'Write', file_path: 'C:\\vault\\02_Work\\note.md', content: 'x' })
  await $.tool.call({ tool: 'Write', file_path: PATH, content: 'x', agentId: 'a1' })
  await $.session.state({ status: 'idle' })
  await settle()

  expect(commands).toEqual([])
})
