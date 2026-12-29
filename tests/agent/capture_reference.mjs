// Capture AgentSession reference events, requests and session entries from the
// read-only Pi 1.12.0 installation using an in-process mocked fetch transport.
import { createAgentSession, SessionManager, SettingsManager } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/index.js";
import { stream as streamChat } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-ai/dist/api/openai-completions.js";
import { mkdtempSync, readFileSync, writeFileSync, mkdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

process.env.OPENAI_API_KEY = "fixture-key";
const DIR = dirname(fileURLToPath(import.meta.url));
const scenarios = JSON.parse(readFileSync(join(DIR, "fixtures", "scenarios.json"), "utf8"));

const DROP_KEYS = new Set(["timestamp", "durationMs", "thinkingLevel", "sections"]);

function normValue(value) {
  if (Array.isArray(value)) return value.map(normValue);
  if (value === null || typeof value !== "object") return value;
  const out = {};
  for (const [key, item] of Object.entries(value)) {
    if (DROP_KEYS.has(key)) continue;
    out[key] = normValue(item);
  }
  return out;
}

function normMessage(message) {
  if (!message || typeof message !== "object") return normValue(message);
  if (message.role === "system") {
    const out = { role: "system", content: "" };
    if (message.toolsAdded && message.toolsAdded.length > 0) out.toolsAdded = normValue(message.toolsAdded);
    if (message.toolsRemoved && message.toolsRemoved.length > 0) out.toolsRemoved = normValue(message.toolsRemoved);
    return out;
  }
  return normValue(message);
}

function makeMessageNormEvent(raw, idMap) {
  const event = raw && typeof raw === "object" ? raw : {};
  switch (event.type) {
    case "message_start":
    case "message_end":
      return { type: event.type, message: normMessage(event.message) };
    case "message_update": {
      const ev = normValue(event.assistantMessageEvent);
      // Reference streaming events share mutable partial message objects; the
      // provider goldens already pin exact provider event snapshots, so agent
      // loop goldens compare the stable delta/toolCall fields only.
      if (ev && typeof ev === "object") delete ev.partial;
      return { type: "message_update", assistantMessageEvent: ev };
    }
    case "message":
      return { type: "message", message: normMessage(event.message) };
    case "turn_end":
      return {
        type: "turn_end",
        message: normMessage(event.message),
        toolResults: (event.toolResults || []).map(normMessage),
      };
    case "agent_end":
      return {
        type: "agent_end",
        messages: (event.messages || []).map(normMessage),
        willRetry: event.willRetry === true,
      };
    case "tool_execution_end":
      return {
        type: "tool_execution_end",
        toolCallId: event.toolCallId,
        toolName: event.toolName,
        result: normValue(event.result),
        isError: event.isError === true,
      };
    case "tool_execution_start":
      return { type: "tool_execution_start", toolCallId: event.toolCallId, toolName: event.toolName, args: normValue(event.args) };
    case "tool_execution_update":
      return { type: "tool_execution_update", toolCallId: event.toolCallId, toolName: event.toolName, args: normValue(event.args), partialResult: normValue(event.partialResult) };
    case "compaction_start":
      return { type: "compaction_start", reason: event.reason };
    case "compaction_end": {
      const out = { type: "compaction_end", reason: event.reason };
      if (event.result !== undefined) {
        const r = event.result;
        out.result = {
          summary: r.summary,
          firstKeptEntryId: idMap.get(r.firstKeptEntryId) || r.firstKeptEntryId,
          tokensBefore: r.tokensBefore,
          estimatedTokensAfter: r.estimatedTokensAfter,
          usage: normValue(r.usage),
          details: normValue(r.details),
        };
      } else {
        out.result = null;
      }
      out.aborted = event.aborted === true;
      out.willRetry = event.willRetry === true;
      if (event.errorMessage !== undefined) out.errorMessage = event.errorMessage;
      return out;
    }
    case "entry_appended":
      return { type: "entry_appended", entry: normEntry(event.entry, idMap) };
    case "auto_retry_start":
      return { type: "auto_retry_start", attempt: event.attempt, maxAttempts: event.maxAttempts, delayMs: event.delayMs, errorMessage: event.errorMessage };
    case "auto_retry_end": {
      const out = { type: "auto_retry_end", success: event.success === true, attempt: event.attempt };
      if (event.finalError !== undefined) out.finalError = event.finalError;
      return out;
    }
    case "agent_start":
    case "turn_start":
      return { type: event.type };
    default:
      return normValue(event);
  }
}

function normEntry(entry, idMap) {
  if (!entry || typeof entry !== "object") return normValue(entry);
  if (entry.type === "message") {
    return { type: "message", message: normMessage(entry.message) };
  }
  if (entry.type === "compaction") {
    const out = {
      type: "compaction",
      summary: entry.summary,
      firstKeptEntryId: idMap.get(entry.firstKeptEntryId) || entry.firstKeptEntryId,
      tokensBefore: entry.tokensBefore,
    };
    if (entry.details !== undefined) out.details = normValue(entry.details);
    if (entry.usage !== undefined) out.usage = normValue(entry.usage);
    if (entry.fromHook !== undefined) out.fromHook = entry.fromHook === true;
    if (entry.systemMessage !== undefined) out.systemMessage = normMessage(entry.systemMessage);
    return out;
  }
  if (entry.type === "context_edit") {
    return {
      type: "context_edit",
      targetId: idMap.get(entry.targetId) || entry.targetId,
      replacement: entry.replacement === undefined ? null : normValue(entry.replacement),
    };
  }
  return null;
}

function normRequest(hit) {
  const url = new URL(hit.url);
  let body = hit.body;
  try { body = JSON.parse(body); } catch { /* keep raw */ }
  if (body && typeof body === "object" && !Array.isArray(body)) {
    // The agent-loop fixtures focus on message/tool projection; the coding-agent
    // built-in system prompt sections and random cache key are normalized away.
    if (body.system !== undefined) delete body.system;
    if (body.instructions !== undefined) delete body.instructions;
    if (body.prompt_cache_key !== undefined) delete body.prompt_cache_key;
    if (Array.isArray(body.messages)) {
      body.messages = body.messages.filter((message) => !(message && message.role === "system"));
    }
  }
  return { method: hit.method, path: url.pathname, body: normValue(body) };
}

function usageTotal(messages) {
  const total = { input: 0, output: 0, cacheRead: 0, cacheWrite: 0, totalTokens: 0, reasoning: 0 };
  for (const message of messages) {
    if (message.role !== "assistant" || !message.usage) continue;
    for (const key of Object.keys(total)) total[key] += message.usage[key] || 0;
  }
  return total;
}

async function runScenario(scenario) {
  const dir = mkdtempSync(join(tmpdir(), "pi-agent-ref-"));
  try {
    const model = scenario.model;
    const requests = [];
    let responseIndex = 0;
    const fetchImpl = async (input, init) => {
      const url = typeof input === "string" ? input : input.url;
      const bodyText = typeof init?.body === "string" ? init.body : "";
      requests.push({ url, method: init?.method || "GET", body: bodyText });
      if (init?.signal?.aborted) throw new Error("fetch aborted");
      const response = scenario.responses[responseIndex++];
      if (!response) throw new Error(`unexpected provider request ${responseIndex}`);
      if (response.frames) {
        return new Response(response.frames.join(""), {
          status: response.status,
          headers: { "content-type": response.contentType || "text/event-stream" },
        });
      }
      return new Response(response.body || "", {
        status: response.status,
        headers: { "content-type": response.contentType || "application/json" },
      });
    };
    let activeSession = null;
    const customTools = scenario.tools.map((tool) => ({
      name: tool.name,
      label: tool.name,
      description: tool.description,
      parameters: tool.parameters,
      async execute() {
        const behavior = tool.behavior || { kind: "fixed_text", text: "ok" };
        if (behavior.kind === "abort_after") {
          if (activeSession) activeSession.agent.abort();
        }
        return {
          content: [{ type: "text", text: behavior.text || "" }],
          details: {},
          ...(behavior.kind === "error_text" ? { isError: true } : {}),
        };
      },
    }));
    const settingsManager = SettingsManager.inMemory({
      compaction: scenario.settings.compaction,
      retry: {
        enabled: scenario.settings.maxRetries > 0,
        maxRetries: scenario.settings.maxRetries,
        baseDelayMs: scenario.settings.baseDelayMs,
        maxAgentDelayMs: scenario.settings.maxAgentDelayMs,
      },
    });
    const sessionManager = SessionManager.inMemory(dir);
    const { session } = await createAgentSession({
      cwd: dir,
      agentDir: join(dir, "agent"),
      model,
      sessionManager,
      settingsManager,
      customTools,
      tools: scenario.tools.map((tool) => tool.name),
      noTools: scenario.tools.length === 0,
    });
    activeSession = session;
    session.agent.toolExecution = scenario.tool_execution || "sequential";
    session.agent.streamFunction = (m, context, options) =>
      streamChat(m, context, { ...options, apiKey: "fixture-key", fetch: fetchImpl, maxRetries: 0 });
    session.agent.getApiKey = async () => "fixture-key";
    // The coding-agent builds a host-specific system prompt with machine paths.
    // These fixtures exercise the agent loop with an empty system prompt (like
    // AgentConfig.system_prompt = ""), so only the loop's tool declaration remains.
    session._preparePromptAndToolLoadout = (_options, messages = session.agent.state.messages) => {
      const hasSystem = (messages || []).some((message) => message && message.role === "system");
      return hasSystem ? undefined : { role: "system", content: "", timestamp: Date.now() };
    };
    const rawEvents = [];
    const userMessage = (text) => ({ role: "user", content: [{ type: "text", text }], timestamp: 0 });
    let assistantEnds = 0;
    if (scenario.steering_poll === 1) {
      for (const text of scenario.steering) session.agent.steer(userMessage(text));
    }
    session.subscribe((event) => {
      rawEvents.push(JSON.parse(JSON.stringify(event)));
      if (event.type === "message_end" && event.message?.role === "assistant") {
        assistantEnds++;
        if (scenario.steering_poll >= 2 && assistantEnds === scenario.steering_poll - 1) {
          for (const text of scenario.steering) session.agent.steer(userMessage(text));
        }
        if (scenario.follow_up_poll >= 1 && assistantEnds === scenario.follow_up_poll) {
          for (const text of scenario.follow_up) session.agent.followUp(userMessage(text));
        }
      }
    });
    await session.prompt(scenario.prompt);
    const branch = sessionManager.getBranch();
    const relevant = branch.filter((entry) => entry.type === "message" || entry.type === "compaction" || entry.type === "context_edit");
    const idMap = new Map(relevant.map((entry, index) => [entry.id, `entry-${index}`]));
    const events = rawEvents
      .filter((event) => event.type !== "agent_settled")
      .map((event) => makeMessageNormEvent(event, idMap));
    const messageEnds = events.filter((event) => event.type === "message_end").map((event) => event.message);
    const sessionEntries = relevant.map((entry) => normEntry(entry, idMap)).filter(Boolean);
    const compactionTriggers = [];
    for (const event of events) {
      if (event.type === "compaction_start") {
        compactionTriggers.push({ reason: event.reason, start: true, end: false });
      } else if (event.type === "compaction_end") {
        const trigger = { reason: event.reason, start: false, end: true, willRetry: event.willRetry };
        if (event.result) {
          trigger.tokensBefore = event.result.tokensBefore;
          trigger.estimatedTokensAfter = event.result.estimatedTokensAfter;
          trigger.firstKeptEntryId = event.result.firstKeptEntryId;
        }
        if (event.errorMessage) trigger.errorMessage = event.errorMessage;
        compactionTriggers.push(trigger);
      }
    }
    const retries = events.filter((event) => event.type === "auto_retry_start" || event.type === "auto_retry_end");
    return {
      requests: requests.map(normRequest),
      events,
      messages: messageEnds,
      sessionEntries,
      usage: usageTotal(messageEnds),
      compactionTriggers,
      retries,
    };
  } finally {
    try { rmSync(dir, { recursive: true, force: true }); } catch { /* ignore */ }
  }
}

const only = process.argv[2];
mkdirSync(join(DIR, "golden"), { recursive: true });
let count = 0;
for (const scenario of scenarios) {
  if (only && scenario.name !== only) continue;
  const golden = await runScenario(scenario);
  writeFileSync(join(DIR, "golden", scenario.name + ".json"), JSON.stringify(golden, null, 2) + "\n");
  count++;
  console.log("captured", scenario.name, "events", golden.events.length, "entries", golden.sessionEntries.length, "requests", golden.requests.length);
}
console.log("captured", count, "agent goldens");
