# Pi Extensions (EES)

| File | Purpose |
|---|---|
| `ees-dap.ts` | DAP debugging tools for pi: `dap_start`, `dap_inspect`, `dap_control`, `dap_stop`, `/dap-selftest`. TCP + debugpy; one active session; binds 127.0.0.1. |

## Install
```bash
cp extensions/ees-dap.ts ~/.pi/agent/extensions/
# adapter (debugpy) in a persistent venv:
python3 -m venv ~/.ees/dap-venv && ~/.ees/dap-venv/bin/pip install debugpy
```

## Verify
`pi --print --no-session '/dap-selftest'` then read `/tmp/dap-selftest.log` — expect `SELFTEST: PASS`.

## Known DAP gotcha (fixed here)
debugpy defers the `attach`/`launch` **response** until `configurationDone`. Awaiting the attach
response deadlocks: fire it, set breakpoints, then `configurationDone`, then wait for `stopped`.
