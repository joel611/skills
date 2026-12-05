// Cloudflare staging deployment (Alchemy v2). `staging` is the only deployed environment.
//
//   bun run plan:staging --env-file .env.staging
//   bun run deploy:staging --env-file .env.staging
import * as Alchemy from "alchemy";
import * as Cloudflare from "@alchemy.run/cloudflare";
import * as Config from "effect/Config";
import * as Effect from "effect/Effect";
import * as Option from "effect/Option";
import * as Redacted from "effect/Redacted";

const APP = "<app>";
const STAGE = "staging";

const secret = (name: string) => Config.NonEmptyString(name).pipe(Config.map(Redacted.make));

export default Alchemy.Stack(
  APP,
  {
    providers: Cloudflare.providers(),
    // State lives in a Worker on the same Cloudflare account, so CI and laptops share it.
    state: Cloudflare.state(),
  },
  Effect.gen(function* () {
    const stage = yield* Alchemy.Stage;
    if (stage !== STAGE) return yield* Effect.die(new Error(`Only the "${STAGE}" stage is deployed, got "${stage}"`));

    // Applies pending migrations on each deploy. Flat .sql files and drizzle-kit directories both work.
    const db = yield* Cloudflare.D1.Database("db", { migrations: "./packages/db/migrations" });

    const domain = yield* Config.option(Config.NonEmptyString("APP_DOMAIN"));
    const origin = yield* Config.NonEmptyString("APP_ORIGIN");
    if (!URL.canParse(origin) || !origin.startsWith("https://") || new URL(origin).origin !== origin) {
      return yield* Effect.die(new Error("APP_ORIGIN must be an HTTPS origin with no trailing slash"));
    }

    const worker = yield* Cloudflare.Worker("web", {
      // Fixed, so APP_ORIGIN (https://<name>.<account-subdomain>.workers.dev) is known before the first deploy.
      name: `${APP}-${STAGE}`,
      main: "./apps/worker/src/index.ts",
      compatibility: { date: "<yyyy-mm-dd>" },
      // Bound as env.ASSETS automatically.
      assets: { directory: "./apps/web/dist", runWorkerFirst: ["/api/*"] },
      ...(Option.isSome(domain) && { domain: { name: domain.value } }),
      crons: ["15 * * * *"],
      env: {
        DB: db,
        APP_ORIGIN: origin,
        API_KEY: yield* secret("API_KEY"),
      },
    });

    return { url: worker.url.as<string>() };
  }),
);
