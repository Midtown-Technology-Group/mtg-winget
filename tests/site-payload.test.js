// Run after pwsh -File ./scripts/prepare_site.ps1 in a clean checkout.
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");

const root = join(__dirname, "..");
const site = join(root, "_site");
const data = join(root, "api", "data");

// Use the API's default staged data directory with no remote fallback.
delete process.env.WINGET_DATA_ROOT;
delete process.env.WEBSITE_HOSTNAME;

function json(directory, file) {
  return JSON.parse(readFileSync(join(directory, file), "utf8"));
}

test("Static Web Apps requires a default document even with a root rewrite", () => {
  const html = readFileSync(join(site, "index.html"), "utf8");
  assert.ok(html.trim(), "_site/index.html is empty");
  assert.equal(html, readFileSync(join(root, "index.html"), "utf8"));
});

test("static discovery agrees with the REST source and API", () => {
  const feed = require("../api/lib/feed");
  const source = json(site, "source.json");
  const information = json(site, "information.json");
  assert.deepEqual(source, json(root, "source.json"));
  assert.equal(source.data.sourceType, "Microsoft.Rest");
  assert.deepEqual(information, json(root, "information.json"));
  assert.deepEqual(information, feed.information());
  assert.equal(information.Data.SourceIdentifier, source.data.sourceIdentifier);
});

test("staged routes reach discovery files and the search function", () => {
  const { routes } = json(site, "staticwebapp.config.json");
  const { bindings } = json(root, "api/manifestSearch/function.json");
  const search = bindings.find(binding => binding.type === "httpTrigger");
  assert.ok(search?.methods.includes("post"), "manifestSearch must accept POST");
  for (const [method, path, target] of [
    ["GET", "/", "/source.json"],
    ["GET", "/information", "/information.json"],
    ["GET", "/api/information", "/information.json"],
    ["POST", "/manifestSearch", `/api/${search.route}`]
  ]) {
    const match = routes.find(({ route, methods }) =>
      route === path && (methods === undefined || (Array.isArray(methods) && methods.includes(method)))
    );
    assert.equal(match?.rewrite, target, `${method} ${path} must rewrite to ${target}`);
  }
});

test("the staged API can resolve every indexed package version offline", async () => {
  const feed = require("../api/lib/feed");
  assert.deepEqual(json(data, "source.json"), json(root, "source.json"));
  const index = json(data, "index.json");
  assert.deepEqual(index, json(root, "index.json"));
  assert.ok(index.packages.length, "empty package index");
  for (const { PackageIdentifier, Versions } of index.packages) {
    assert.ok(Versions.length, `no versions for ${PackageIdentifier}`);
    for (const { PackageVersion } of Versions) {
      const label = `${PackageIdentifier} ${PackageVersion}`;
      const manifest = await feed.packageManifest(PackageIdentifier, PackageVersion);
      assert.equal(manifest?.Data.PackageIdentifier, PackageIdentifier, label);
      const version = manifest.Data.Versions.find(v => v.PackageVersion === PackageVersion);
      assert.ok(version?.Installers.length, `no staged installers for ${label}`);
    }
  }
});
