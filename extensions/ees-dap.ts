/**
 * ees-dap.ts — Minimal DAP (Debug Adapter Protocol) tools for pi.
 *
 * Purpose: in-agent debugging (breakpoints, stack, variables, eval) without leaving
 * the session — v1: one active debug session, TCP transport, designed and tested
 * against debugpy (venv: /tmp/dap-venv).
 *
 * Tools: dap_start, dap_inspect, dap_control, dap_stop. Command: /dap-selftest.
 * security: local-only; binds 127.0.0.1; no secrets involved.
 */
import net from "node:net";
import { spawn, type ChildProcess } from "node:child_process";
import { appendFileSync } from "node:fs";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";
import { StringEnum } from "@earendil-works/pi-ai";

// ---------- DAP client (single active session) ----------

interface DapMessage { seq?: number; type: string; command?: string; request_seq?: number; success?: boolean; event?: string; body?: any; message?: string }

const MAX_LOG = 4000;
let conn: net.Socket | null = null;
let child: ChildProcess | null = null;
let seq = 0;
const pending = new Map<number, { resolve: (v: any) => void; reject: (e: Error) => void }>();
const events: DapMessage[] = [];
const eventWaiters: Array<{ test: (m: DapMessage) => boolean; resolve: (m: DapMessage) => void }> = [];
let buf = Buffer.alloc(0);
let stoppedThread: number | null = null;

function frame(msg: object): Buffer {
	const json = Buffer.from(JSON.stringify(msg), "utf8");
	return Buffer.concat([Buffer.from(`Content-Length: ${json.length}\r\n\r\n`, "utf8"), json]);
}

function send(command: string, args: object = {}): Promise<any> {
	const s = ++seq;
	return new Promise((resolve, reject) => {
		pending.set(s, { resolve, reject });
		conn!.write(frame({ seq: s, type: "request", command, arguments: args }));
		setTimeout(() => { if (pending.has(s)) { pending.delete(s); reject(new Error(`DAP timeout: ${command}`)); } }, 15000);
	});
}

function waitForEvent(name: string, timeoutMs = 20000): Promise<DapMessage> {
	const idx = events.findIndex((e) => e.event === name);
	if (idx >= 0) return Promise.resolve(events.splice(idx, 1)[0]);
	return new Promise((resolve, reject) => {
		const w = { test: (m: DapMessage) => m.event === name, resolve };
		eventWaiters.push(w);
		setTimeout(() => {
			const i = eventWaiters.indexOf(w);
			if (i >= 0) { eventWaiters.splice(i, 1); reject(new Error(`DAP timeout waiting for event: ${name}`)); }
		}, timeoutMs);
	});
}

function handleMessage(m: DapMessage): void {
	if (m.type === "response" && m.request_seq !== undefined) {
		const p = pending.get(m.request_seq);
		if (p) { pending.delete(m.request_seq); m.success ? p.resolve(m.body) : p.reject(new Error(`DAP ${m.command}: ${m.message ?? "failed"}`)); }
	} else if (m.type === "event") {
		if (m.event === "stopped") stoppedThread = m.body?.threadId ?? stoppedThread;
		const w = eventWaiters.findIndex((x) => x.test(m));
		if (w >= 0) { const [x] = eventWaiters.splice(w, 1); x.resolve(m); } else events.push(m);
	}
}

function connect(port: number, attempts = 20): Promise<void> {
	return new Promise((resolve, reject) => {
		const tryOnce = (left: number) => {
			const s = net.connect(port, "127.0.0.1");
			s.once("connect", () => { s.removeAllListeners("error"); conn = s; wire(s); resolve(); });
			s.once("error", () => { s.destroy(); if (left > 0) setTimeout(() => tryOnce(left - 1), 500); else reject(new Error(`DAP connect failed after retries (port ${port})`)); });
		};
		const wire = (s: net.Socket) => {
			s.on("data", (d: Buffer) => {
				buf = Buffer.concat([buf, d]);
				for (;;) {
					const head = buf.indexOf("\r\n\r\n");
					if (head < 0) break;
					const m = /Content-Length: (\d+)/.exec(buf.subarray(0, head).toString());
					if (!m) break;
					const len = Number(m[1]);
					if (buf.length < head + 4 + len) break;
					try { handleMessage(JSON.parse(buf.subarray(head + 4, head + 4 + len).toString("utf8"))); } catch { /* skip malformed */ }
					buf = buf.subarray(head + 4 + len);
				}
			});
		};
		tryOnce(attempts);
	});
}

function active(): boolean { return conn !== null && child !== null && !child.killed; }

async function teardown(): Promise<string> {
	const wasActive = active();
	try { if (wasActive) await send("disconnect", { terminateDebuggee: true }); } catch { /* already gone */ }
	try { child?.kill(); } catch { /* gone */ }
	conn?.destroy();
	conn = null; child = null; stoppedThread = null; events.length = 0;
	for (const [, p] of Array.from(pending)) p.reject(new Error("session closed"));
	pending.clear();
	return wasActive ? "disconnected" : "no active session";
}

async function snapshot(evaluate?: string): Promise<any> {
	const out: any = { stack: [], scopes: [], evaluated: undefined };
	if (stoppedThread === null) { const t = await send("threads", {}); stoppedThread = t.threads?.[0]?.id ?? null; }
	const st = await send("stackTrace", { threadId: stoppedThread, levels: 10 });
	out.stack = (st.stackFrames ?? []).map((f: any) => `${f.name} @ ${f.source?.path ?? "?"}:${f.line}`);
	const top = st.stackFrames?.[0];
	if (top) {
		const sc = await send("scopes", { frameId: top.id });
		for (const s of (sc.scopes ?? []).slice(0, 4)) {
			const v = await send("variables", { variablesReference: s.variablesReference });
			out.scopes.push({ scope: s.name, vars: (v.variables ?? []).slice(0, 20).map((x: any) => `${x.name}=${x.value}`) });
		}
		if (evaluate !== undefined) {
			const e = await send("evaluate", { frameId: top.id, expression: evaluate, context: "repl" });
			out.evaluated = e.result;
		}
	}
	return out;
}

// ---------- Extension ----------

export default function eesDapExtension(pi: ExtensionAPI) {
	pi.registerTool({
		name: "dap_start",
		label: "DAP Start",
		description: "Launch a program under a DAP debug adapter (default: debugpy) and stop at the first breakpoint. Sets breakpoints in the same call. One active debug session at a time.",
		promptSnippet: "Launch a program under the DAP debugger and stop at breakpoints.",
		promptGuidelines: ["Use dap_start to begin an in-agent debugging session before dap_inspect/dap_control."],
		parameters: Type.Object({
			program: Type.String({ description: "Script to debug (absolute path)" }),
			adapterCommand: Type.Optional(Type.Array(Type.String(), { description: 'Adapter + target command. Default: ["/home/efka/.ees/dap-venv/bin/python","-m","debugpy","--listen","127.0.0.1:<port>"] + [program]' })),
			cwd: Type.Optional(Type.String()),
			breakpoints: Type.Optional(Type.Array(Type.Object({ file: Type.String(), lines: Type.Array(Type.Number()) }))),
		}),
		async execute(_id, params) {
			await teardown();
			const port = 5678 + Math.floor(Math.random() * 100);
			const cmd = params.adapterCommand ?? ["/home/efka/.ees/dap-venv/bin/python", "-m", "debugpy", "--listen", `127.0.0.1:${port}`, "--wait-for-client"];
			child = spawn(cmd[0], [...cmd.slice(1), params.program], { cwd: params.cwd ?? process.cwd(), stdio: ["ignore", "ignore", "pipe"] });
			let stderr = "";
			child.stderr?.on("data", (d) => { stderr = (stderr + d).slice(-MAX_LOG); });
			await new Promise((r) => setTimeout(r, 1500)); // adapter listen warmup
			await connect(port);
			await send("initialize", { clientID: "ees", adapterID: "python", locale: "en", pathFormat: "path", linesStartAt1: true, columnsStartAt1: true, supportsVariableType: true, supportsRunInTerminalRequest: false });
			// DAP ordering: debugpy defers the attach/launch RESPONSE until configurationDone.
			// Awaiting it here deadlocks, so fire it and let the response land later.
			void send("attach", { name: "ees", type: "python", request: "attach", connect: { host: "127.0.0.1", port }, justMyCode: false }).catch(() => {});
			await new Promise((r) => setTimeout(r, 300)); // let the adapter arm its listener
			if (params.breakpoints?.length) {
				for (const bp of params.breakpoints) await send("setBreakpoints", { source: { path: bp.file }, breakpoints: bp.lines.map((line) => ({ line })) });
			}
			const done = send("configurationDone", {});
			const stopped = await Promise.race([waitForEvent("stopped", 20000).then(() => "stopped"), done.then(() => "exited")]);
			return { content: [{ type: "text", text: `debug session active (${stopped}${stoppedThread !== null ? `, thread ${stoppedThread}` : ""}). Use dap_inspect / dap_control.` }], details: { state: stopped, stderr: stderr || undefined } };
		},
	});

	pi.registerTool({
		name: "dap_inspect",
		label: "DAP Inspect",
		description: "Snapshot the paused debug session: call stack, variable scopes, and optionally evaluate an expression in the top frame.",
		parameters: Type.Object({ evaluate: Type.Optional(Type.String({ description: "Expression to evaluate in the top frame" })) }),
		async execute(_id, params) {
			if (!active()) return { content: [{ type: "text", text: "no active debug session (dap_start first)" }] };
			const out = await snapshot(params.evaluate);
			return { content: [{ type: "text", text: JSON.stringify(out, null, 1).slice(0, MAX_LOG) }], details: out };
		},
	});

	pi.registerTool({
		name: "dap_control",
		label: "DAP Control",
		description: "Resume/step the paused debug session. Waits for the next stop (breakpoint) or program exit.",
		parameters: Type.Object({ action: StringEnum(["continue", "pause", "stepOver", "stepInto", "stepOut", "disconnect"] as const) }),
		async execute(_id, params) {
			if (params.action === "disconnect") return { content: [{ type: "text", text: await teardown() }] };
			if (!active()) return { content: [{ type: "text", text: "no active debug session" }] };
			if (params.action === "pause") await send("pause", { threadId: stoppedThread ?? 1 });
			else await send(params.action, { threadId: stoppedThread ?? 1 });
			const ev = await Promise.race([waitForEvent("stopped", 20000), waitForEvent("terminated", 20000), waitForEvent("exited", 20000)]);
			return { content: [{ type: "text", text: `after ${params.action}: ${ev.event}${ev.event === "stopped" ? ` (thread ${stoppedThread})` : ""}` }], details: { event: ev.event } };
		},
	});

	pi.registerTool({
		name: "dap_stop",
		label: "DAP Stop",
		description: "Terminate the current debug session and clean up the adapter process.",
		parameters: Type.Object({}),
		async execute() { return { content: [{ type: "text", text: await teardown() }] }; },
	});

	pi.registerCommand("dap-selftest", {
		description: "End-to-end DAP selftest: debug /home/efka/.ees/dap-test.py, breakpoint line 7, inspect, eval r==7.0",
		handler: async (_args, ctx) => {
			const results: string[] = [];
			const report = (ok: boolean, lines: string[]) => {
				try { appendFileSync("/tmp/dap-selftest.log", lines.join("\n") + "\n"); } catch { /* best effort */ }
				process.stderr.write(lines.join("\n") + "\n");
			};
			try {
				const prog = "/home/efka/.ees/dap-test.py";
				const port = 5678 + Math.floor(Math.random() * 100);
				child = spawn("/home/efka/.ees/dap-venv/bin/python", ["-m", "debugpy", "--listen", `127.0.0.1:${port}`, "--wait-for-client", prog], { stdio: ["ignore", "ignore", "ignore"] });
				await new Promise((r) => setTimeout(r, 1500));
				await connect(port);
				await send("initialize", { clientID: "ees", adapterID: "python", locale: "en", pathFormat: "path", linesStartAt1: true, columnsStartAt1: true });
				void send("attach", { name: "ees", type: "python", request: "attach", connect: { host: "127.0.0.1", port }, justMyCode: false }).catch(() => {});
				await new Promise((r) => setTimeout(r, 300));
				await send("setBreakpoints", { source: { path: prog }, breakpoints: [{ line: 7 }] });
				const doneP = send("configurationDone", {});
				await Promise.race([waitForEvent("stopped", 20000), doneP]);
				results.push("stopped@bp OK");
				stoppedThread = (await send("threads", {})).threads[0].id;
				const st = await send("stackTrace", { threadId: stoppedThread, levels: 5 });
				results.push(`stack OK (${st.stackFrames.length} frames)`);
				const top = st.stackFrames[0];
				const sc = await send("scopes", { frameId: top.id });
				const vars = await send("variables", { variablesReference: sc.scopes[0].variablesReference });
				results.push(`vars OK (${vars.variables.length})`);
				const ev = await send("evaluate", { frameId: top.id, expression: "r", context: "repl" });
				const pass = String(ev.result).includes("7.0");
				results.push(`eval r=${ev.result} ${pass ? "PASS" : "FAIL"}`);
				await teardown();
				results.push(`SELFTEST: ${pass ? "PASS" : "FAIL"}`);
				report(pass, results);
			} catch (e: any) {
				await teardown();
				report(false, [...results, `SELFTEST: FAIL — ${String(e?.message ?? e)}`]);
			}
		},
	});
}
