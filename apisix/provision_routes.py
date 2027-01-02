import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


MANIFEST_PATH = Path(__file__).with_name("routes.json")


def load_manifest(path: Path = MANIFEST_PATH) -> dict:
    with path.open(encoding="utf-8") as manifest_file:
        manifest = json.load(manifest_file)
    validate_manifest(manifest)
    return manifest


def validate_manifest(manifest: dict) -> None:
    if not isinstance(manifest, dict):
        raise ValueError("APISIX route manifest must be a JSON object")

    upstreams = manifest.get("upstreams")
    routes = manifest.get("routes")
    if not isinstance(upstreams, list) or not isinstance(routes, list):
        raise ValueError("Manifest must contain upstreams and routes lists")

    upstream_ids = set()
    route_ids = set()
    for collection_name, resources, seen_ids in (
        ("upstreams", upstreams, upstream_ids),
        ("routes", routes, route_ids),
    ):
        for resource in resources:
            if not isinstance(resource, dict):
                raise ValueError(f"Every {collection_name} entry must be an object")
            resource_id = resource.get("id")
            if not isinstance(resource_id, str) or not resource_id:
                raise ValueError(f"Every {collection_name} entry needs an id")
            if resource_id in seen_ids:
                raise ValueError(f"Duplicate {collection_name} id: {resource_id}")
            seen_ids.add(resource_id)

    for route in routes:
        upstream_id = route.get("upstream_id")
        if upstream_id not in upstream_ids:
            raise ValueError(
                f"Route {route['id']} references an unknown upstream"
            )


def apply_manifest(
    manifest: dict,
    admin_url: str,
    admin_key: str,
) -> None:
    validate_manifest(manifest)
    if not admin_key:
        raise ValueError("APISIX_ADMIN_KEY is required to apply routes")

    base_url = admin_url.rstrip("/")
    for collection_name in ("upstreams", "routes"):
        for resource in manifest[collection_name]:
            resource_id = quote(resource["id"], safe="")
            url = (
                f"{base_url}/apisix/admin/{collection_name}/{resource_id}"
            )
            body = {
                name: value
                for name, value in resource.items()
                if name != "id"
            }
            request = Request(
                url,
                data=json.dumps(body).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "X-API-KEY": admin_key,
                },
                method="PUT",
            )
            try:
                with urlopen(request, timeout=5) as response:
                    if not 200 <= response.status < 300:
                        raise RuntimeError(
                            f"APISIX rejected {collection_name}/{resource_id} "
                            f"with HTTP {response.status}"
                        )
            except HTTPError as error:
                raise RuntimeError(
                    f"APISIX rejected {collection_name}/{resource_id} "
                    f"with HTTP {error.code}"
                ) from None
            except URLError as error:
                raise RuntimeError(
                    f"APISIX Admin API is unreachable for "
                    f"{collection_name}/{resource_id}"
                ) from error


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Preview or provision CircleUp APISIX routes."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Send PUT requests to the APISIX Admin API; default is dry-run.",
    )
    args = parser.parse_args(argv)

    try:
        manifest = load_manifest()
        if not args.apply:
            print("Dry run only; no APISIX requests were sent.")
            for collection_name in ("upstreams", "routes"):
                for resource in manifest[collection_name]:
                    print(f"{collection_name}/{resource['id']}: {resource['name']}")
            return 0

        admin_key = os.environ.get("APISIX_ADMIN_KEY", "")
        if not admin_key:
            raise ValueError(
                "Set APISIX_ADMIN_KEY from an approved secret source before "
                "using --apply"
            )
        admin_url = os.environ.get(
            "APISIX_ADMIN_URL",
            "http://127.0.0.1:9180",
        )
        apply_manifest(manifest, admin_url, admin_key)
        print("APISIX upstreams and routes applied.")
        return 0
    except (OSError, ValueError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
