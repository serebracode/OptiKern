# Local Glyphs MCP 1.11.0 compatibility fix

Upstream: https://github.com/thierryc/Glyphs-mcp, tag v1.11.0.
License: Apache 2.0; see [upstream license](glyphs-mcp-LICENSE).
Local modification, 2026-12-07; not an upstream release.

Glyphs 3.5's Reload Scripts calls `clearConsole` on the scripting handler's
output object. Glyphs MCP's `GlyphsMCPOutputCollectorV2` implements only
`setWrite:` and `setWriteError:`, causing an unrecognized-selector exception.

[Patch](glyphs-mcp-1.11.0-clear-console.patch): add a void-returning native
`clearConsole` method and the equivalent Python fallback; clear both captured
streams, require the method when validating helpers, and bump helper ABI to 3
so module reloads cannot reuse an incompatible Objective-C class. The patch
also adds regression coverage for native-style and fallback collectors.

Applied locally to the installed plug-in's `code_execution.py`. Original file:
`~/Library/Application Support/OptiKern/backups/glyphs-mcp-1.11.0-code_execution.py`.
The running V2 class was extended with the same method to recover without
restarting Glyphs or changing documents. The persisted V3 class was separately
constructed and tested in native PyObjC.

Validation: all 12 upstream code-execution tests passed using Glyphs Python
3.11 and its installed dependencies. Native Reload Scripts succeeded and the
OptiKern submenu was read back after asynchronous menu population. Native
clear/write-after-clear assertions passed. No fonts were edited or saved.

The OptiKern installer does not install or patch Glyphs MCP. This records the
local fix independently of OptiKern's numerical model. A future Glyphs MCP
upgrade may replace this local change.
