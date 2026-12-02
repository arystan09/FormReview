"""Build separately, then verify the default user and real HTTP container health."""

import json
import subprocess
import time
import urllib.error
import urllib.request


def docker(*arguments: str) -> str:
    return subprocess.check_output(["docker", *arguments], text=True).strip()


def check_image(public: bool) -> None:
    arguments = ["run", "--detach", "--publish", "127.0.0.1::8000"]
    if public:
        arguments.extend(["--env", "FORMREVIEW_PUBLIC_DEMO=1"])
    container = docker(*arguments, "formreview:local")
    try:
        uid = docker("exec", container, "id", "-u")
        if uid != "10001":
            raise RuntimeError(f"Expected default UID 10001, got {uid}")
        address = docker("port", container, "8000/tcp")
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            state = json.loads(docker("inspect", container))[0]["State"]
            if not state["Running"]:
                raise RuntimeError("Container exited before becoming healthy")
            if state.get("Health", {}).get("Status") == "healthy":
                break
            time.sleep(1)
        else:
            raise RuntimeError("Container did not become healthy within 60 seconds")
        with urllib.request.urlopen(f"http://{address}/health/live", timeout=3) as response:
            if response.status != 200 or json.load(response) != {"status": "ok"}:
                raise RuntimeError("Unexpected real HTTP liveness response")
        if public:
            with urllib.request.urlopen(
                f"http://{address}/demo/alder-replay", timeout=3
            ) as response:
                assert response.status == 200 and b"synthetic replay" in response.read()
            request = urllib.request.Request(f"http://{address}/accounts/login/", method="POST")
            try:
                urllib.request.urlopen(request, timeout=3)
            except urllib.error.HTTPError as error:
                assert error.code == 403
            else:
                raise RuntimeError("Public container accepted a mutation")
        print("PASS: default UID 10001, Docker healthy, HTTP liveness; public=" + str(public))
    finally:
        docker("rm", "--force", container)


if __name__ == "__main__":
    check_image(False)
    check_image(True)
