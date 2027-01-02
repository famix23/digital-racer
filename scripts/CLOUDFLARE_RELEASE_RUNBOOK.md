# Cloudflare release topology

The production storefront (both `digitalracer.store` and `www.digitalracer.store`) is served by the `digital-racer` Cloudflare Worker in its production environment. The Wrangler configuration and existing Worker build/asset packaging are authoritative. The separate legacy Pages project has no custom domain and only serves its own `digital-racer.pages.dev` address.

On 2027-01-02 the legacy Pages project's automatic production deployments and automatic preview branch deployments were paused using its own Git integration controls. Its existing deployment was preserved. The Pages project attempted to deploy the repository without the Worker asset packaging and failed with the Pages 20,000-file limit. Do not move the production domain to Pages or change GitHub branch protection to work around that limit.

## Release procedure
- Validate repository changes using the normal deterministic build and CI test suite.
- Require a successful Worker build/preview for the actual proposed commit and all required GitHub checks; do not override failed checks.
- Publish via the existing main branch Worker deployment workflow. Confirm the deployed commit and successful production build in Cloudflare.
- Verify the homepage, catalog, representative product and category URLs, robots.txt, XML sitemaps, canonical/alternate tags, image URLs and checkout preview via non-mutating requests to the public domain. Verify relevant new routes and redirects explicitly. Do not complete a payment or create an order as a smoke test.
- Inspect the diagnostic workflow after release and investigate errors; an HTTP success does not imply Google indexing.
- If a release needs rollback, restore a known-good Worker version via the normal authorized rollback process. Keep DNS, custom domain bindings, storage and checkout unchanged.

The legacy Pages pause is reversible by enabling production and/or preview deployments in the Pages project's branch controls. Only reactivate it for an independently validated legacy use case with a compatible build output. Pausing Pages does not pause Workers Builds.

Reference: https://developers.cloudflare.com/pages/configuration/branch-build-controls/
