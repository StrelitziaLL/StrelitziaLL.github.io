# Deep Space

A very dark, nearly black outer-space theme for the Claude desktop and mobile apps.

- **Colors**: dark mode only. Near-black grays with the faintest touch of blue and a starlight-blue accent. Danger stays red, success green and warning amber.
- **Backdrop**: a quiet starfield of small white, cool and warm stars, with a few brighter ones that have soft glints. Some stars twinkle slowly, and every so often a shooting star streaks across. With reduced motion on, the stars hold still and the shooting stars stay hidden.
- **Messages**: dark navy bubbles for your messages and near-black cards for replies.
- **Sound** (press the speaker in the title bar): a low cosmic hum with faint star chimes, plus quiet cues.

The terminal and editors don't draw themes.

## Running it

Load it from this folder for one session:

```bash
claude --plugin-dir /path/to/claude-themes/deep-space
```

For sessions the desktop app starts, add the folder's absolute path to `CLAUDE_CODE_PLUGIN_DIRS`, in your environment or in the `env` block of `~/.claude/settings.json`.

`hooks/make-colors.js` and `hooks/make-colors.d.ts` are Claude Code's own palette helper, copied in unchanged. Copy them in again from a newer build when the design system updates.
