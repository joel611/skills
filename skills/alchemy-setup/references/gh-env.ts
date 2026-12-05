// Syncs the non-empty keys of an env file to the `staging` GitHub environment (`bun run gh:env`).
// Run `bun run gh:setup-ci` first: it creates the environment.
//
//   bun run gh:env                     upload .env.staging
//   bun run gh:env --dry-run           print what would be set (names only)
//   bun run gh:env --file <path>       upload another env file
//
// Keys in VARIABLE_KEYS become environment variables and everything else a secret, matching what
// .github/workflows/deploy.yml reads from `vars.*` and `secrets.*`. Empty and commented-out keys are
// skipped, and nothing is deleted from GitHub. Values go to `gh` on stdin, never on the command line.
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { parseArgs, parseEnv } from "node:util";

const ENVIRONMENT = "staging";
// Non-secret keys only. Match this to the `vars.*` lines in deploy.yml.
const VARIABLE_KEYS = new Set(["APP_ORIGIN", "APP_DOMAIN"]);

export function entriesOf(text: string) {
  return Object.entries(parseEnv(text)).flatMap(([name, value]) =>
    value ? [{ name, value, kind: VARIABLE_KEYS.has(name) ? "variable" : "secret" }] : [],
  );
}

if (import.meta.main) {
  const { values } = parseArgs({
    options: { file: { type: "string", default: ".env.staging" }, "dry-run": { type: "boolean", default: false } },
  });
  const entries = entriesOf(readFileSync(values.file, "utf8"));
  for (const { name, value, kind } of entries) {
    console.log(`${values["dry-run"] ? "would set" : "set"} ${kind} ${name}`);
    if (values["dry-run"]) continue;
    const result = spawnSync("gh", [kind, "set", name, "--env", ENVIRONMENT], { input: value, encoding: "utf8" });
    if (result.status !== 0) throw new Error(`gh ${kind} set ${name} failed: ${result.error?.message ?? result.stderr.trim()}`);
  }
  console.log(`${entries.length} entries${values["dry-run"] ? " (dry run, nothing uploaded)" : " uploaded"}`);
}
