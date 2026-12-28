#!/usr/bin/env node
// Captures reference pi-ai 1.12.0 request wire shapes and normalized AssistantMessageEvents
// for the task 11 OpenAI transport fixtures using an in-process fetch boundary.
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { normalizeContext } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-ai/dist/utils/transcript.js";
import { stream as streamChat } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-ai/dist/api/openai-completions.js";
import { stream as streamResponses } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-ai/dist/api/openai-responses.js";

const DIR = "tests/providers/openai";
const scenes = JSON.parse(readFileSync(join(DIR, "fixtures/scenarios.json"), "utf8"));
const SELECTED_HEADERS = ["authorization", "content-type", "accept", "session-id", "x-client-request-id", "x-session-id"];

function normValue(value) {
  if (Array.isArray(value)) return value.map(normValue);
  if (value && typeof value === "object") {
    const out = {};
    for (const key of Object.keys(value)) {
      if (value[key] === undefined) continue;
      out[key] = normValue(value[key]);
    }
    return out;
  }
  return value;
}

function normMessage(message) {
  const out = normValue(message);
  delete out.timestamp;
  delete out.durationMs;
  if (typeof out.argumentsError === "string" && out.argumentsError.length > 0) {
    out.argumentsError = "<argumentsError>";
  }
  return out;
}

function normEvent(event) {
  const out = normValue(event);
  if (out.partial) out.partial = normMessage(out.partial);
  if (out.message) out.message = normMessage(out.message);
  if (out.error) out.error = normMessage(out.error);
  if (out.toolCall) out.toolCall = normValue(out.toolCall);
  if (typeof out.toolCall?.argumentsError === "string" && out.toolCall.argumentsError.length > 0) {
    out.toolCall.argumentsError = "<argumentsError>";
  }
  if (out.delta && typeof out.delta === "object") out.delta = normValue(out.delta);
  return out;
}

function requestFromFetch(url, init) {
  const headers = new Headers(init?.headers ?? {});
  const picked = {};
  for (const name of SELECTED_HEADERS) {
    const value = headers.get(name);
    if (value !== null) picked[name] = value;
  }
  const bodyText = typeof init?.body === "string" ? init.body : "";
  let body = null;
  if (bodyText) {
    try { body = JSON.parse(bodyText); } catch { body = bodyText; }
  }
  return {
    method: (init?.method ?? "GET").toUpperCase(),
    path: new URL(String(url)).pathname,
    headers: picked,
    body,
  };
}

async function runScenario(scene) {
  const requests = [];
  let served = false;
  const http = scene.http;
  const fetchImpl = async (input, init) => {
    if (served) throw new Error("unexpected second request");
    served = true;
    const url = typeof input === "string" ? input : input.url;
    const mergedInit = typeof input === "string" ? init : { method: input.method, headers: input.headers, body: init?.body ?? input.body, ...init };
    requests.push(requestFromFetch(url, mergedInit));
    const headers = { "content-type": http.contentType };
    for (const [k, v] of Object.entries(http.headers ?? {})) headers[k] = v;
    if (http.status >= 400) {
      return new Response(http.body ?? "", { status: http.status, headers });
    }
    return new Response(http.frames.join(""), { status: http.status, headers });
  };
  const options = { ...(scene.options ?? {}), fetch: fetchImpl, maxRetries: 0 };
  const context = normalizeContext(scene.context);
  const model = scene.model;
  const stream = scene.api === "responses" ? streamResponses(model, context, options) : streamChat(model, context, options);
  const events = [];
  for await (const event of stream) {
    events.push(normEvent(event));
  }
  return { request: requests[0] ?? null, events };
}

const golden = {};
for (const scene of scenes) {
  golden[scene.name] = await runScenario(scene);
  writeFileSync(join(DIR, "golden", scene.name + ".json"), JSON.stringify(normValue(golden[scene.name]), null, 2) + "\n");
}
console.log("captured", scenes.length, "openai provider goldens");
