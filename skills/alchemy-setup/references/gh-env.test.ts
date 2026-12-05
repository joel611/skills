import assert from "node:assert/strict";
import { test } from "node:test";
import { entriesOf } from "./gh-env.ts";

test("env file keys split into variables and secrets, empty and commented keys skipped", () => {
  const entries = entriesOf("APP_ORIGIN=https://a.example\nAPI_KEY=k\nSOMETHING_NEW=s\nEMPTY_KEY=\n# COMMENTED=x\n");
  assert.deepEqual(entries.sort((a, b) => a.name.localeCompare(b.name)), [
    { name: "API_KEY", value: "k", kind: "secret" },
    { name: "APP_ORIGIN", value: "https://a.example", kind: "variable" },
    { name: "SOMETHING_NEW", value: "s", kind: "secret" },
  ]);
});
