#!/usr/bin/env node
/**
 * ees-run.mjs — headless gate-runner CLI on the official pi SDK
 * (@earendil-works/pi-coding-agent).
 *
 * Runs one headless agent session with a task prompt and writes an evidence
 * receipt JSON. `--selftest` validates the SDK import, arg parsing, and
 * receipt schema without calling any LLM (default verification path).
 *
 * Exit codes: 0 = OK, 1 = error.
 */

import { parseArgs } from "node:util";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";

// Installed location of the pi SDK on this machine. Used as a fallback when
// the package is not resolvable from the script's own directory.
const SDK_ABSOLUTE_PATH =
	"/home/efka/.local/lib/node_modules/@earendil-works/pi-coding-agent/dist/index.js";

const USAGE = `ees-run.mjs — headless gate-runner on the pi SDK

Usage:
  node scripts/ees-run.mjs --task "<prompt>" --out <receipt.json>
  node scripts/ees-run.mjs --selftest
  node scripts/ees-run.mjs --help

Options:
  --task <prompt>      Task prompt for one headless session.
  --out <receipt.json> Path of the evidence receipt JSON to write.
  --selftest           Validate SDK import + arg parsing + receipt schema
                       without calling any LLM. Exits 0 on success.
  --help               Print this usage text.

Receipt shape:
  { startedAt, finishedAt, task, model, provider,
    events: { toolCalls, prompts }, result, status }
  status is DONE | FAILED | ABORTED.

Exit codes: 0 = OK, 1 = error.
`;

/** Parse CLI argv into typed options; returns an error message on bad input. */
export function parseCli(argv) {
	let parsed;
	try {
		parsed = parseArgs({
			args: argv,
			options: {
				task: { type: "string" },
				out: { type: "string" },
				selftest: { type: "boolean", default: false },
				help: { type: "boolean", default: false },
			},
			allowPositionals: false,
		});
	} catch (error) {
		return { error: error instanceof Error ? error.message : String(error) };
	}
	const { task, out, selftest, help } = parsed.values;
	if (help) return { help: true };
	if (selftest) return { selftest: true };
	if (!task) return { error: "--task <prompt> is required (or use --selftest)" };
	if (!out) return { error: "--out <receipt.json> is required (or use --selftest)" };
	return { task, out };
}

/** Structural check of an evidence receipt against the documented schema. */
export function isValidReceipt(receipt) {
	if (receipt === null || typeof receipt !== "object") return false;
	const r = receipt;
	return (
		typeof r.startedAt === "string" &&
		typeof r.finishedAt === "string" &&
		typeof r.task === "string" &&
		(typeof r.model === "string" || r.model === null) &&
		(typeof r.provider === "string" || r.provider === null) &&
		r.events !== null &&
		typeof r.events === "object" &&
		Number.isInteger(r.events.toolCalls) &&
		r.events.toolCalls >= 0 &&
		Number.isInteger(r.events.prompts) &&
		r.events.prompts >= 0 &&
		typeof r.result === "string" &&
		["DONE", "FAILED", "ABORTED"].includes(r.status)
	);
}

/** Import the pi SDK; resolve by name first, fall back to the absolute path. */
export async function loadSdk() {
	try {
		return await import("@earendil-works/pi-coding-agent");
	} catch {
		return await import(SDK_ABSOLUTE_PATH);
	}
}

/** Selftest: SDK import + arg parsing + receipt schema, no LLM call. */
export async function runSelftest() {
	const checks = [];

	// 1. SDK import.
	const sdk = await loadSdk();
	const sdkOk = typeof sdk.createAgentSession === "function" && typeof sdk.SessionManager === "function";
	checks.push({ name: "sdk-import", ok: sdkOk });

	// 2. Arg parsing: good input, run input, missing values, unknown flag.
	const good = parseCli(["--task", "do the gate", "--out", "r.json"]);
	const self = parseCli(["--selftest"]);
	const missing = parseCli([]);
	const bad = parseCli(["--task", "x"]); // no --out
	checks.push({
		name: "arg-parsing",
		ok:
			!good.error && good.task === "do the gate" && good.out === "r.json" &&
			self.selftest === true &&
			typeof missing.error === "string" &&
			typeof bad.error === "string",
	});

	// 3. Receipt schema: a valid receipt passes, mutated ones fail.
	const valid = {
		startedAt: "2026-02-14T00:00:00.000Z",
		finishedAt: "2026-02-14T00:01:00.000Z",
		task: "t",
		model: "test-model",
		provider: "test-provider",
		events: { toolCalls: 2, prompts: 1 },
		result: "ok",
		status: "DONE",
	};
	const broken = [
		{ ...valid, status: "MAYBE" },
		{ ...valid, events: { toolCalls: -1, prompts: 1 } },
		{ ...valid, result: undefined },
	];
	checks.push({
		name: "receipt-schema",
		ok: isValidReceipt(valid) && broken.every((b) => !isValidReceipt(b)),
	});

	for (const check of checks) {
		console.log(`selftest: ${check.ok ? "PASS" : "FAIL"} ${check.name}`);
	}
	return checks.every((c) => c.ok) ? 0 : 1;
}

/** Run one headless session and write the evidence receipt. */
export async function runTask(task, outPath) {
	const startedAt = new Date().toISOString();
	const sdk = await loadSdk();
	const { session } = await sdk.createAgentSession({
		// In-memory session: a gate run leaves no session files behind.
		sessionManager: sdk.SessionManager.inMemory(),
	});

	let status = "DONE";
	let result = "";
	let toolCalls = 0;
	let prompts = 0;

	const unsubscribe = session.subscribe((event) => {
		if (event.type === "tool_execution_end") toolCalls += 1;
		if (event.type === "agent_start") prompts += 1;
	});

	const onSigint = () => {
		status = "ABORTED";
		void session.abort();
	};
	process.on("SIGINT", onSigint);

	try {
		await session.prompt(task);
		result = session.getLastAssistantText() ?? "";
	} catch (error) {
		status = "FAILED";
		result = error instanceof Error ? error.message : String(error);
	} finally {
		process.off("SIGINT", onSigint);
		unsubscribe();
		session.dispose();
	}

	const finishedAt = new Date().toISOString();
	const receipt = {
		startedAt,
		finishedAt,
		task,
		model: session.model?.id ?? null,
		provider: session.model?.provider ?? null,
		events: { toolCalls, prompts },
		result,
		status,
	};

	mkdirSync(dirname(outPath), { recursive: true });
	writeFileSync(outPath, `${JSON.stringify(receipt, null, 2)}\n`, "utf8");
	console.log(`ees-run: ${status} — receipt written to ${outPath}`);
	return status === "DONE" ? 0 : 1;
}

async function main() {
	const argv = process.argv.slice(2);
	const parsed = parseCli(argv);
	if (parsed.error) {
		console.error(`ees-run: error: ${parsed.error}`);
		console.error(USAGE);
		return 1;
	}
	if (parsed.help) {
		console.log(USAGE);
		return 0;
	}
	if (parsed.selftest) return runSelftest();
	return runTask(parsed.task, parsed.out);
}

// Only auto-run when executed directly; importing the module runs nothing.
const isDirectRun = process.argv[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href;
if (isDirectRun || process.env.EES_RUN_FORCE_MAIN === "1") {
	main()
		.then((code) => process.exit(code))
		.catch((error) => {
			console.error(`ees-run: fatal: ${error instanceof Error ? error.stack : error}`);
			process.exit(1);
		});
}
