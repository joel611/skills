// One-shot stack: mints the scoped Cloudflare token CI deploys with and writes it, with the
// account id, to the `staging` GitHub environment. Run it by hand with an admin profile, not from CI:
//
//   bun run gh:setup-ci --profile admin
//
// The admin credential (Global API Key, or a token with User > API Tokens > Write and
// Account > API Tokens > Write) is root: use it only here. OAuth cannot manage API tokens.
import * as Alchemy from "alchemy";
import * as Cloudflare from "@alchemy.run/cloudflare";
import * as GitHub from "@alchemy.run/github";
import * as Effect from "effect/Effect";
import * as Layer from "effect/Layer";
import * as Redacted from "effect/Redacted";

const owner = "<owner>";
const repository = "<repo>";

export default Alchemy.Stack(
  `${repository}-github`,
  {
    providers: Layer.mergeAll(Cloudflare.providers(), GitHub.providers()),
    // Same remote state as the main stack, so the minted token survives this machine.
    state: Cloudflare.state(),
  },
  Effect.gen(function* () {
    // Resolved from the profile in use, so no CLOUDFLARE_ACCOUNT_ID env var is needed.
    const { accountId } = yield* yield* Cloudflare.CloudflareEnvironment;

    // Least privilege for the app stack. Add a group per extra resource type (see SKILL.md).
    const apiToken = yield* Cloudflare.ApiToken.AccountApiToken("CIToken", {
      accountId,
      policies: [
        {
          effect: "allow",
          permissionGroups: [
            "Workers Scripts Write",
            // `Cloudflare.state()` keeps its auth token in the account's Secrets Store.
            "Secrets Store Write",
            "D1 Write",
            "Account Settings Write",
            "Workers Tail Read",
          ],
          resources: { [`com.cloudflare.api.account.${accountId}`]: "*" },
        },
        // Custom domain (`APP_DOMAIN`). Drop this policy if the app never binds one.: zone-scoped groups, so they nest under the account.
        {
          effect: "allow",
          permissionGroups: ["Zone Read", "DNS Write", "Workers Routes Write"],
          resources: {
            [`com.cloudflare.api.account.${accountId}`]: {
              "com.cloudflare.api.account.zone.*": "*",
            },
          },
        },
      ],
    });

    const environment = yield* GitHub.Environment("staging", { owner, repository, name: "staging" });

    yield* GitHub.Secret("cf-api-token", {
      owner,
      repository,
      environment,
      name: "CLOUDFLARE_API_TOKEN",
      value: apiToken.value,
    });

    yield* GitHub.Secret("cf-account-id", {
      owner,
      repository,
      environment,
      name: "CLOUDFLARE_ACCOUNT_ID",
      value: Redacted.make(accountId),
    });
  }),
);
