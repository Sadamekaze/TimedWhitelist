"""Create the TimedWhitelist plugin if needed and submit the verified release."""
import base64
import hashlib
import http.client
import json
import os
from pathlib import Path
import tomllib
import zipfile

key = os.environ.get("CALCITE_CREATOR_KEY")
if not key:
    raise SystemExit("Set CALCITE_CREATOR_KEY in GitHub Actions.")


def studio(tool, **fields):
    if tool != "list_projects":
        fields["project"] = "timed_whitelist"
    request = {"jsonrpc": "2.0", "method": "tools/call", "id": 1,
               "params": {"name": tool, "arguments": fields}}
    client = http.client.HTTPSConnection("calcitemc.com", timeout=90)
    try:
        client.request("POST", "/mcp", json.dumps(request),
                       {"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
        response = client.getresponse()
        if response.status != 200:
            raise SystemExit(f"Studio {tool} failed with HTTP {response.status}")
        result = json.load(response).get("result")
        if not result or result.get("isError"):
            message = (result or {}).get("content", [{}])[0].get("text", "Invalid MCP response")
            reason = message.replace(key, "[redacted]").splitlines()[0][:360]
            raise SystemExit(f"Studio rejected {tool}: {reason}")
        return result["structuredContent"]["data"]
    finally:
        client.close()


bundle = Path("timed_whitelist.calcite")
with zipfile.ZipFile(bundle) as archive:
    manifest = tomllib.loads(archive.read("plugin.toml").decode())
    description = archive.read("assets/description.md").decode()
    assert manifest["id"] == "timed_whitelist"
tag = os.environ["RELEASE_TAG"]
assert tag == "v" + manifest["version"]
data = bundle.read_bytes()
digest = hashlib.sha256(data).hexdigest()
retry = os.environ.get("MEDIA_ONLY") == "true"
if not any(row["id"] == "timed_whitelist" for row in studio("list_projects")):
    if retry:
        raise SystemExit("Project missing")
    listing = manifest["directory"]
    studio("create_project", kind="plugin", name=manifest["name"],
           summary=listing["summary"], description=description,
           tags=listing["tags"], category=listing["category"],
           repository=listing["source"], homepage=listing["homepage"],
           issues=listing["issues"], commands=listing["commands"],
           license=listing.get("license", "All Rights Reserved"))
draft = studio("get_project")
if draft["id"] != "timed_whitelist" or draft["kind"] != "plugin":
    raise SystemExit("Expected the timed_whitelist plugin project.")
for entry in studio("list_releases"):
    if entry["version"] == manifest["version"]:
        if entry["sha256"] != digest:
            raise SystemExit("This version already has a different bundle. Use a new version.")
        break
else:
    if retry:
        raise SystemExit("Release missing")
    entry = studio("upload_release", revision=draft["revision"], tag=tag,
                   bundle=base64.b64encode(data).decode("ascii"))
    if entry["id"] != "timed_whitelist" or entry["sha256"] != digest:
        raise SystemExit("Unexpected Studio receipt.")
if entry["state"] not in {"pending", "approved", "published"}:
    raise SystemExit("Check the release status in Studio.")
print("TimedWhitelist", tag, entry["state"])

try:
    media = studio("list_media")["media"]
except SystemExit as exc:
    if entry["state"] == "pending" and str(exc) == "Studio rejected list_media: not_owner":
        print("::warning::Studio has not granted media access yet. Artwork deferred.")
        raise SystemExit(0)
    raise
for kind, filename, alt in [
    ("icon", "icon.png", "Gold pocket watch with a green check mark"),
    ("gallery", "banner.png", "Timed Whitelist with a pocket watch and checklist"),
]:
    if any(row["kind"] == kind and row["state"] in {"approved", "pending"} for row in media):
        continue
    image = Path(".github/art", filename).read_bytes()
    studio("upload_media", kind=kind, alt=alt, base64=base64.b64encode(image).decode())
    print(filename, "submitted")
