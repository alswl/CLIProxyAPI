#!/usr/bin/env python3
"""Build and exercise a local-only image using synthetic credentials and an internal mock."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import socketserver
import threading
from http.client import HTTPConnection
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener
import uuid

ROOT = Path(__file__).resolve().parents[1]
CLIENT_KEY = "verify-client-6d984574e84c41b2"
ADMIN_KEY = "verify-management-fc44a2b1"
UPSTREAM_KEY = "verify-upstream-6d984574e84c41b2"
OPENER = build_opener(ProxyHandler({}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", required=True)
    parser.add_argument("--go", default="go", dest="go_binary")
    parser.add_argument("--revision", required=True)
    parser.add_argument("--ca-bundle", type=Path, required=True, help="public CA certificates only")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    docker = ["docker", "--context", args.context]
    suffix = uuid.uuid4().hex[:8]
    network = "cliproxy-verify-" + suffix
    image = "cliproxyapi:verify-" + args.revision[:12]
    mock_image = "cliproxyapi-mock:verify-" + args.revision[:12]
    containers = []
    checks = []
    forwards = []
    report = {"revision": args.revision, "image": image, "mock_image": mock_image,
              "context": args.context, "release_approved": False, "checks": checks}

    def run(command, **kwargs):
        return subprocess.check_output(command, text=True, **kwargs).strip()

    def dc(*command):
        return run(docker + list(command))

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)
        print("PASS " + name, flush=True)

    def url_for(container, port):
        # Internal Docker networks deliberately do not publish ports in Docker 29.
        # Relay bytes via docker exec stdin/stdout; the app gets no external route.
        class Relay(socketserver.BaseRequestHandler):
            def handle(self):
                process = subprocess.Popen(docker + ["exec", "-i", mock, "/mock", "dial",
                    container + ":" + str(port)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL)
                def upload():
                    try:
                        while data := self.request.recv(65536):
                            process.stdin.write(data)
                            process.stdin.flush()
                    except (OSError, ValueError):
                        pass
                    finally:
                        try:
                            process.stdin.close()
                        except (OSError, ValueError):
                            pass
                threading.Thread(target=upload, daemon=True).start()
                try:
                    while data := process.stdout.read1(65536):
                        self.request.sendall(data)
                except OSError:
                    pass
                finally:
                    process.terminate()
                    process.wait()
        class Server(socketserver.ThreadingTCPServer):
            daemon_threads = True
        server = Server(("127.0.0.1", 0), Relay)
        forwards.append(server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return "http://127.0.0.1:" + str(server.server_address[1])

    def request(base, path, key=None, body=None):
        headers = {}
        if key:
            headers["Authorization"] = "Bearer " + key
        if body is not None:
            headers["Content-Type"] = "application/json"
        req = Request(base + path, data=body, headers=headers)
        try:
            with OPENER.open(req, timeout=8) as response:
                return response.status, response.read(), dict(response.headers)
        except HTTPError as error:
            return error.code, error.read(), dict(error.headers)

    def ready(base):
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            try:
                if request(base, "/healthz")[0] == 200:
                    return
            except (URLError, OSError):
                pass
            time.sleep(0.1)
        raise AssertionError("container did not become ready")

    with tempfile.TemporaryDirectory(prefix="cliproxy-verify-") as temporary:
        work = Path(temporary)
        env = dict(os.environ, CGO_ENABLED="0", GOTOOLCHAIN="local", GOOS="linux")
        architecture = dc("info", "--format", "{{.Architecture}}")
        env["GOARCH"] = {"aarch64": "arm64", "arm64": "arm64", "x86_64": "amd64", "amd64": "amd64"}[architecture]
        report["go_version"] = run([args.go_binary, "version"])
        run([args.go_binary, "build", "-mod=readonly", "-trimpath", "-buildvcs=false",
             "-ldflags=-X main.Version=local-verify -X main.Commit=" + args.revision,
             "-o", str(work / "cli-proxy-api"), "./cmd/server"], cwd=ROOT, env=env)
        run([args.go_binary, "build", "-mod=readonly", "-trimpath", "-buildvcs=false",
             "-o", str(work / "mock-upstream"), "./tools/containercheck/mock"], cwd=ROOT, env=env)
        report["binary_sha256"] = hashlib.sha256((work / "cli-proxy-api").read_bytes()).hexdigest()
        report["ca_bundle_sha256"] = hashlib.sha256(args.ca_bundle.read_bytes()).hexdigest()
        ca_data = args.ca_bundle.read_bytes()
        if b"PRIVATE KEY" in ca_data or b"BEGIN CERTIFICATE" not in ca_data:
            raise ValueError("CA bundle must contain only public certificates")
        shutil.copyfile(args.ca_bundle, work / "ca-certificates.crt")
        shutil.copyfile(ROOT / "Dockerfile.verify", work / "Dockerfile")
        fixtures = work / "fixtures"
        fixtures.mkdir()
        config = f'''config-version: 8
server:
  server-id: "11111111-2222-4333-8444-555555555555"
  host: "0.0.0.0"
  port: 8317
  max-request-body-bytes: 8388608
  kv-store:
    disabled: true
access:
  api-keys: ["{CLIENT_KEY}"]
management:
  allow-remote: false
  secret-key: ""
oauth:
  auth-dir: "/state/auth"
api-keys:
  openai-compatibility:
    - name: "mock"
      base-url: "http://mock:8080/v1"
      keys:
        - api-key: "{UPSTREAM_KEY}"
      models:
        - name: "mock-model"
          alias: "mock-model"
'''
        (fixtures / "default.yaml").write_text(config)
        (fixtures / "panel.yaml").write_text(config.replace("  allow-remote: false", "  disable-control-panel: false\n  allow-remote: false"))
        (fixtures / "remote-catalog.yaml").write_text(config + '\nmodels:\n  catalog: "https://example.invalid/models.json"\n')
        (work / "Dockerfile.mock").write_text('FROM scratch\nCOPY mock-upstream /mock\nUSER 65532:65532\nENTRYPOINT ["/mock"]\n')
        dc("build", "--network=none", "-t", image, str(work))
        dc("build", "--network=none", "-f", str(work / "Dockerfile.mock"), "-t", mock_image, str(work))
        report["image_id"] = dc("image", "inspect", image, "--format", "{{.Id}}")
        dc("network", "create", "--internal", network)
        try:
            mock = "cliproxy-mock-" + suffix
            containers.append(mock)
            dc("run", "-d", "--name", mock, "--network", network, "--network-alias", "mock",
               "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges", "--memory=64m",
               "--pids-limit=64", mock_image)
            mock_url = url_for(mock, 8080)

            def start(name, fixture, admin=False, require_url=True):
                containers.append(name)
                command = ["run", "-d", "--name", name, "--network", network,
                    "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
                    "--memory=224m", "--memory-swap=224m", "--cpus=1", "--pids-limit=128",
                    "--tmpfs", "/state:rw,nosuid,nodev,uid=65532,gid=65532,mode=0700",
                    "--tmpfs", "/tmp:rw,nosuid,nodev,mode=1777",
                    "-e", "HTTP_PROXY=http://mock:8080", "-e", "HTTPS_PROXY=http://mock:8080",
                    "-e", "http_proxy=http://mock:8080", "-e", "https_proxy=http://mock:8080",
                    "-e", "ALL_PROXY=", "-e", "all_proxy=", "-e", "NO_PROXY=mock,localhost,127.0.0.1",
                    "-e", "no_proxy=mock,localhost,127.0.0.1"]
                if admin:
                    command += ["-e", "MANAGEMENT_PASSWORD=" + ADMIN_KEY]
                dc(*command, image, "--config", "/fixtures/" + fixture)
                return url_for(name, 8317) if require_url else None

            default = start("cliproxy-default-" + suffix, "default.yaml")
            ready(default)
            check("default startup and health", request(default, "/healthz")[0] == 200)
            check("missing device key rejected", request(default, "/v1/models")[0] == 401)
            check("wrong device key rejected", request(default, "/v1/models", "wrong-synthetic-key")[0] == 401)
            check("valid device key accepted", request(default, "/v1/models", CLIENT_KEY)[0] == 200)
            check("panel omitted from config is disabled", request(default, "/management.html")[0] == 404)
            check("management key omitted disables API", request(default, "/v8/management/config")[0] == 404)

            panel_name = "cliproxy-panel-" + suffix
            panel = start(panel_name, "panel.yaml", admin=True)
            ready(panel)
            status, content, _ = request(panel, "/management.html")
            expected = json.loads((ROOT / "supply.lock.json").read_text())["committed_files"]["internal/managementasset/static/management.html"]
            check("embedded panel exact bytes without asset directory", status == 200 and len(content) == expected["size"] and hashlib.sha256(content).hexdigest() == expected["sha256"])
            check("unauthenticated management rejected", request(panel, "/v8/management/config")[0] in (401, 403))
            check("synthetic management key accepted", request(panel, "/v8/management/config", ADMIN_KEY)[0] == 200)
            for path in ("/v8/management/server/latest-version", "/v8/management/plugins/store",
                         "/v0/management/latest-version", "/v0/management/plugin-store"):
                check("remote supplier route disabled " + path, request(panel, path, ADMIN_KEY)[0] == 410)

            payload = {"model": "mock-model", "input": "synthetic integration check", "stream": False}
            status, content, _ = request(panel, "/v1/responses", CLIENT_KEY, json.dumps(payload).encode())
            check("Responses non-streaming through mock upstream", status == 200 and b"synthetic-verified" in content)
            payload["stream"] = True
            stream_request = Request(panel + "/v1/responses", data=json.dumps(payload).encode(),
                headers={"Authorization": "Bearer " + CLIENT_KEY, "Content-Type": "application/json"})
            with OPENER.open(stream_request, timeout=8) as response:
                received = b""
                while b"synthetic-verified" not in received:
                    line = response.readline()
                    if not line:
                        raise AssertionError("stream ended before first delta")
                    received += line
                check("Responses delta arrives before upstream completion", True)
                request(mock_url, "/__release", body=b"")
                received += response.read()
                check("Responses stream completes", b"response.completed" in received)
            # The server rejects an oversized Content-Length before reading bytes.
            connection = HTTPConnection("127.0.0.1", int(panel.rsplit(":", 1)[1]), timeout=8)
            connection.putrequest("POST", "/v1/responses")
            connection.putheader("Authorization", "Bearer " + CLIENT_KEY)
            connection.putheader("Content-Length", "8388609")
            connection.endheaders()
            check("request body limit enforced", connection.getresponse().status == 413)
            connection.close()
            _, stats, _ = request(mock_url, "/__stats")
            report["mock_stats"] = json.loads(stats)
            check("only expected mock requests, no captured supplier traffic",
                  report["mock_stats"] == {"requests": 2, "unexpected": 0, "auth_failures": 0})
            info = json.loads(dc("inspect", panel_name))[0]
            check("unprivileged read-only container without host bind mounts", info["Config"]["User"] == "65532:65532" and info["HostConfig"]["ReadonlyRootfs"] and not any(m["Type"] == "bind" for m in info["Mounts"]))
            check("internal network denies external routing", json.loads(dc("network", "inspect", network))[0]["Internal"] is True)
            report["container_stats"] = dc("stats", "--no-stream", "--format", "{{json .}}", panel_name)

            invalid = "cliproxy-invalid-" + suffix
            start(invalid, "remote-catalog.yaml", require_url=False)
            exit_code = run(docker + ["wait", invalid], timeout=30)
            invalid_logs = subprocess.run(docker + ["logs", invalid], text=True, capture_output=True)
            report["invalid_config_exit_code"] = int(exit_code)
            check("remote catalog configuration refuses startup", "absolute local" in (invalid_logs.stdout + invalid_logs.stderr)
                  and dc("inspect", invalid, "--format", "{{.State.Running}}") == "false")
            report["passed"] = True
        except Exception as error:
            report["passed"] = False
            report["error"] = str(error)
            report["container_logs"] = {name: subprocess.run(docker + ["logs", name], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout[-12000:] for name in containers}
            raise
        finally:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(report, indent=2) + "\n")
            for server in forwards:
                server.shutdown()
                server.server_close()
            for name in containers:
                subprocess.run(docker + ["rm", "-f", name], capture_output=True)
            subprocess.run(docker + ["network", "rm", network], capture_output=True)
    print("Verification report: " + str(args.report), flush=True)


if __name__ == "__main__":
    main()
