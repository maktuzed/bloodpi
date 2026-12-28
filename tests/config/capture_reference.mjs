// Oracle capture for task 10 config/resources fixtures.
// Reads the read-only reference pi 1.12.0 install and writes deterministic
// goldens under tests/config/golden. Paths inside the repository are made
// relative to the repository root; credential keys are replaced by sha256.
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync, readdirSync } from "node:fs";
import { join, resolve } from "node:path";
import { SettingsManager } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/settings-manager.js";
import { ModelRuntime } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/model-runtime.js";
import { loadSkills, formatSkillsForPrompt } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/skills.js";
import { loadPromptTemplates, parseCommandArgs, substituteArgs, expandPromptTemplate } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/prompt-templates.js";
import { loadProjectContextFiles } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/resource-loader.js";
import { buildSystemPromptSections } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/system-prompt.js";
import { resolveModelReference, resolveModelScopeFromModels } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/core/model-resolver.js";
import { loadThemeFromPath } from "/nix/store/lnb025c9cw3w19b185gga4yk4n0cix4y-pi-1.12.0/lib/pi/node_modules/@earendil-works/pi-coding-agent/dist/modes/interactive/theme/theme.js";

const ROOT = resolve(import.meta.dirname, "../..");
const FIX = join(ROOT, "tests/config/fixtures");
const GOLD = join(ROOT, "tests/config/golden");
const cwd = join(FIX, "project");
const agentDir = join(FIX, "agent");

function norm(value) {
  if (typeof value === "string") {
    if (value.startsWith(ROOT + "/")) return value.slice(ROOT.length + 1);
    if (value === ROOT) return ".";
    return value.replaceAll(ROOT + "/", "");
  }
  if (Array.isArray(value)) return value.map(norm);
  if (value && typeof value === "object") {
    const out = {};
    for (const key of Object.keys(value)) {
      if (value[key] !== undefined) out[key] = norm(value[key]);
    }
    return out;
  }
  return value;
}

function writeGolden(name, value) {
  writeFileSync(join(GOLD, name), JSON.stringify(norm(value), null, 2) + "\n");
}

function effective(manager) {
  const chat = { provider: "mock", id: "mock-chat", name: "Mock Chat" };
  const chat2 = { provider: "mock", id: "mock-chat-2", name: "Mock Chat 2" };
  return {
    raw: manager.getSettings(),
    global: manager.getGlobalSettings(),
    project: manager.getProjectSettings(),
    theme: manager.getTheme(),
    themeSetting: manager.getThemeSetting(),
    defaultProvider: manager.getDefaultProvider(),
    defaultModel: manager.getDefaultModel(),
    defaultThinkingLevel: manager.getDefaultThinkingLevel(),
    modelThinkingLevels: manager.getAllModelThinkingLevels(),
    defaultTools: manager.getDefaultTools(),
    steeringMode: manager.getSteeringMode(),
    followUpMode: manager.getFollowUpMode(),
    transport: manager.getTransport(),
    compaction: manager.getCompactionSettings(),
    compactionMockChat: manager.getCompactionSettings(chat),
    compactionMockChat2: manager.getCompactionSettings(chat2),
    compactionEnabled: manager.getCompactionEnabled(),
    compactionReserveTokens: manager.getCompactionReserveTokens(),
    compactionKeepRecentTokens: manager.getCompactionKeepRecentTokens(),
    branchSummary: manager.getBranchSummarySettings(),
    branchSummarySkipPrompt: manager.getBranchSummarySkipPrompt(),
    retry: manager.getRetrySettings(),
    providerRetry: manager.getProviderRetrySettings(),
    retryEnabled: manager.getRetryEnabled(),
    httpIdleTimeoutMs: manager.getHttpIdleTimeoutMs(),
    cacheWarming: manager.getCacheWarmingMode(),
    quietStartup: manager.getQuietStartup(),
    defaultProjectTrust: manager.getDefaultProjectTrust(),
    sessionDir: manager.getSessionDir(),
    enabledModels: manager.getEnabledModels(),
    enableSkillCommands: manager.getEnableSkillCommands(),
    skillPaths: manager.getSkillPaths(),
    promptPaths: manager.getPromptTemplatePaths(),
    themePaths: manager.getThemePaths(),
    notices: manager.getNotices(),
    warnings: manager.getWarnings(),
    hideThinkingBlock: manager.getHideThinkingBlock(),
    doubleEscapeAction: manager.getDoubleEscapeAction(),
    treeFilterMode: manager.getTreeFilterMode(),
    packages: manager.getPackages(),
    extensionPaths: manager.getExtensionPaths(),
    thinkingBudgets: manager.getThinkingBudgets(),
    terminalCapabilityOverrides: manager.getTerminalCapabilityOverrides(),
  };
}

const trusted = SettingsManager.create(cwd, agentDir, { projectTrusted: true });
writeGolden("settings_effective.json", effective(trusted));
const untrusted = SettingsManager.create(cwd, agentDir, { projectTrusted: false });
writeGolden("settings_untrusted.json", effective(untrusted));

const invalidManager = SettingsManager.create(join(FIX, "invalid"), agentDir, { projectTrusted: true });
const invalidErrors = invalidManager.drainErrors().map((entry) => ({
  scope: entry.scope,
  path: entry.path,
  name: entry.error.name,
  class: "invalid-settings-json",
  message: String(entry.error.message).replaceAll("fixture-invalid-secret-value", "<redacted>"),
}));
writeGolden("invalid_diagnostics.json", { errors: invalidErrors });

// Environment and credential precedence.
process.env.MOCK_API_KEY = "fixture-env-mock";
process.env.MOCK_HEADER = "fixture-header-value";
process.env.OPENAI_API_KEY = "fixture-env-openai";
process.env.ANTHROPIC_API_KEY = "fixture-env-anthropic";
process.env.ANTHROPIC_KEY_REF = "fixture-process-anthropic-ref";
process.env.DEEPSEEK_API_KEY = "fixture-env-deepseek";
process.env.GEMINI_API_KEY = "fixture-env-gemini";

const runtime = await ModelRuntime.create({
  authPath: join(agentDir, "auth.json"),
  modelsPath: join(agentDir, "models.json"),
  allowModelNetwork: false,
  refreshOnCreate: false,
});
await runtime.setRuntimeApiKey("openai", "fixture-openai-runtime");

function keyDigest(auth) {
  const key = auth?.auth?.apiKey;
  if (typeof key !== "string") return undefined;
  return createHash("sha256").update(key).digest("hex");
}

const credentialProviders = ["openai", "anthropic", "deepseek", "google", "mock", "literal", "copy"];
const credentials = [];
for (const provider of credentialProviders) {
  const auth = await runtime.getAuth(provider);
  credentials.push({
    provider,
    status: runtime.getProviderAuthStatus(provider),
    source: auth?.source ?? null,
    apiKeySha256: keyDigest(auth) ?? null,
    env: auth?.env ?? null,
    headers: auth?.auth?.headers ?? null,
  });
}
writeGolden("credentials_expected.json", { credentials });

const modelFields = ["id", "name", "provider", "api", "baseUrl", "reasoning", "contextWindow", "maxTokens"];
const customProviders = ["mock", "copy", "literal"];
const models = customProviders.flatMap((provider) =>
  runtime.getModels(provider).map((model) => Object.fromEntries(modelFields.map((field) => [field, model[field]])))
);
const usable = (provider) => provider === "mock";
const refCases = [
  { text: "mock/mock-chat", provider: undefined },
  { text: "mock/mock-chat:high", provider: undefined },
  { text: "mock-chat:low", provider: undefined },
  { text: "Mock Chat 2", provider: undefined },
  { text: "missing/ghost", provider: undefined },
];
const references = refCases.map((entry) => {
  const result = resolveModelReference(
    { text: entry.text, provider: entry.provider, thinkingSuffix: "lenient", fuzzy: true },
    models,
    usable
  );
  if (result.status === "resolved") {
    return { text: entry.text, status: "resolved", model: `${result.model.provider}/${result.model.id}`, thinkingLevel: result.thinkingLevel ?? null, warning: result.warning ?? null };
  }
  if (result.status === "ambiguous") {
    return { text: entry.text, status: "ambiguous", candidates: result.candidates.map((m) => `${m.provider}/${m.id}`), usableCount: result.usableCount, warning: result.warning ?? null };
  }
  return { text: entry.text, status: "not-found", target: result.target ? `${result.target.provider}/${result.target.modelId}:${result.target.thinkingLevel ?? ""}` : null };
});
const scope = resolveModelScopeFromModels(["mock/*", "copy/mock-chat:high", "missing/*", "mock-chat"], models);
writeGolden("models_expected.json", {
  models,
  references,
  scope: {
    scopedModels: scope.scopedModels.map((entry) => ({ model: `${entry.model.provider}/${entry.model.id}`, thinkingLevel: entry.thinkingLevel ?? null })),
    diagnostics: scope.diagnostics,
  },
});

// Resource discovery and rendered context.
const agentsFiles = loadProjectContextFiles({ cwd, agentDir });
const skillPaths = [
  join(cwd, ".pi/skills"),
  join(cwd, ".agents/skills"),
  join(FIX, ".agents/skills"),
  join(agentDir, "skills"),
  join(FIX, "home/.agents/skills"),
];
const skillsResult = loadSkills({ cwd, agentDir, skillPaths, includeDefaults: false });
const skills = [...skillsResult.skills].sort((a, b) => a.filePath.localeCompare(b.filePath));
const skillDiagnostics = [...skillsResult.diagnostics].sort((a, b) =>
  `${a.path ?? ""}|${a.message ?? ""}`.localeCompare(`${b.path ?? ""}|${b.message ?? ""}`)
);
const projectSkillsView = skills.map((skill) => ({
  name: skill.name,
  description: skill.description,
  filePath: skill.filePath,
  disableModelInvocation: skill.disableModelInvocation,
}));

const promptPaths = [join(cwd, ".pi/prompts"), join(agentDir, "prompts")];
const promptsRaw = loadPromptTemplates({ cwd, agentDir, promptPaths, includeDefaults: false });
const seenPrompts = new Map();
const promptCollisions = [];
for (const prompt of promptsRaw.templates) {
  const existing = seenPrompts.get(prompt.name);
  if (existing) {
    promptCollisions.push({
      type: "collision",
      message: `name "${prompt.name}" collision`,
      path: prompt.filePath,
      collision: { resourceType: "prompt", name: prompt.name, winnerPath: existing.filePath, loserPath: prompt.filePath },
    });
  } else {
    seenPrompts.set(prompt.name, prompt);
  }
}
const prompts = [...seenPrompts.values()].sort((a, b) => a.filePath.localeCompare(b.filePath));
const promptDiagnostics = [...promptsRaw.diagnostics, ...promptCollisions].sort((a, b) =>
  `${a.path ?? ""}|${a.message ?? ""}`.localeCompare(`${b.path ?? ""}|${b.message ?? ""}`)
);
const promptView = prompts.map((prompt) => ({
  name: prompt.name,
  description: prompt.description,
  argumentHint: prompt.argumentHint ?? null,
  content: prompt.content,
  filePath: prompt.filePath,
}));

const themeFiles = [
  join(cwd, ".pi/themes/custom-theme.json"),
  join(cwd, ".pi/themes/project-only.json"),
  join(agentDir, "themes/custom-theme.json"),
];
const seenThemes = new Map();
const themeCollisions = [];
const themeDiagnostics = [];
for (const themeFile of themeFiles) {
  try {
    const theme = loadThemeFromPath(themeFile, "truecolor");
    const existing = seenThemes.get(theme.name);
    if (existing) {
      themeCollisions.push({
        type: "collision",
        message: `name "${theme.name}" collision`,
        path: theme.sourcePath ?? themeFile,
        collision: { resourceType: "theme", name: theme.name, winnerPath: existing.sourcePath ?? "", loserPath: theme.sourcePath ?? themeFile },
      });
    } else {
      seenThemes.set(theme.name, theme);
    }
  } catch (error) {
    themeDiagnostics.push({ type: "warning", message: error instanceof Error ? error.message : String(error), path: themeFile });
  }
}
const themes = [...seenThemes.values()]
  .map((theme) => ({ name: theme.name, appearance: theme.appearance, sourcePath: theme.sourcePath }))
  .sort((a, b) => (a.sourcePath ?? "").localeCompare(b.sourcePath ?? ""));

const args = parseCommandArgs('"two words" three \'four five\'');
const reviewTemplate = prompts.find((prompt) => prompt.name === "review");
const expansions = {
  args,
  reviewExpanded: substituteArgs(reviewTemplate.content, args),
  reviewDefaults: substituteArgs(reviewTemplate.content, []),
  checkExpanded: substituteArgs(prompts.find((prompt) => prompt.name === "check").content, ["now"]),
  unknownPrompt: expandPromptTemplate("/unknown arg", prompts),
  reviewPrompt: expandPromptTemplate('/review "two words" three', prompts),
};

const systemPromptText = readFileSync(join(cwd, ".pi/SYSTEM.md"), "utf-8").trim();
const appendSystemPromptText = readFileSync(join(cwd, ".pi/APPEND_SYSTEM.md"), "utf-8").trim();
const sections = buildSystemPromptSections({
  customPrompt: systemPromptText,
  selectedTools: trusted.getDefaultTools(),
  appendSystemPrompt: appendSystemPromptText,
  model: { id: "mock-chat-2", name: "Mock Chat 2", provider: "mock" },
  cwd,
  contextFiles: agentsFiles,
  skills: skills.map((skill) => ({ name: skill.name, description: skill.description, filePath: skill.filePath, disableModelInvocation: skill.disableModelInvocation })),
});
writeGolden("resources_expected.json", {
  agentsFiles,
  skills: { skills: projectSkillsView, diagnostics: skillDiagnostics },
  prompts: { prompts: promptView, diagnostics: promptDiagnostics },
  themes: { themes, diagnostics: [...themeDiagnostics, ...themeCollisions] },
  systemPrompt: { text: systemPromptText },
  appendSystemPrompt: { text: appendSystemPromptText },
  expansions,
  systemPromptSections: sections,
  skillsPrompt: formatSkillsForPrompt(skills, "read").trim(),
});
console.log("captured task 10 goldens");
