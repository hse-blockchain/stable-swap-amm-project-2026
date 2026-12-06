#!/usr/bin/env python3
"""Sign compiled AMM bytecode with your key and submit it to the benchmark
server.

    forge build
    python3 script/submit.py [-u URL] [-w] <bytecode>

    <bytecode>  a forge artifact (out/StarterAMM.sol/StarterAMM.json), a file with
                the hex creation bytecode, or the hex string itself
    -u URL      backend, default http://localhost:3000 (or $AMM_URL)
    -w          wait for the benchmark and print the score

Environment, or a .env file in the current directory:
    AMM_URL           the server
    AMM_AUTHOR        your display name; the first key that uses a name owns it
    AMM_PRIVATE_KEY   hex private key; make one with `cast wallet new`

Needs cast (https://getfoundry.sh) for signing. No Python packages beyond the
standard library.
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

POLL_SECONDS = 2


def die(message: str) -> None:
    print(message, file=sys.stderr)
    sys.exit(1)


def run(cmd, **kwargs) -> str:
    """Run a command and return its stdout, exiting with its stderr on failure."""
    try:
        completed = subprocess.run(cmd, check=True, capture_output=True, text=True, **kwargs)
    except FileNotFoundError:
        die(f"{cmd[0]} not found: install Foundry from https://getfoundry.sh")
    except subprocess.CalledProcessError as exc:
        die(f"{cmd[0]} failed:\n{exc.stderr}")
    return completed.stdout.strip()


def load_dotenv(path: Path = Path(".env")) -> None:
    """Set variables from KEY=VALUE lines of `path` that the environment lacks."""
    if not path.is_file():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def as_hex(text: str):
    """Return normalised 0x-hex if `text` is hex bytecode, else None."""
    digits = text[2:] if text.startswith("0x") else text
    try:
        bytes.fromhex(digits)
    except ValueError:
        return None
    return "0x" + digits


def load_bytecode(arg: str) -> str:
    """Accept a forge artifact, a file holding hex, or a hex string."""
    arg = arg.strip()
    try:
        is_file = Path(arg).is_file()
    except OSError:  # a long hex string is not a valid path
        is_file = False

    if is_file:
        text = Path(arg).read_text().strip()
        if text.startswith("{"):
            try:
                text = json.loads(text)["bytecode"]["object"]
            except (ValueError, KeyError, TypeError):
                die(f"{arg} is not a forge artifact with bytecode.object")
        bytecode = as_hex(text)
        if bytecode is None:
            die(f"{arg} holds neither a forge artifact nor hex bytecode")
    else:
        bytecode = as_hex(arg)
        if bytecode is None:
            die(f"{arg[:40]}: no such file, and not hex bytecode either")

    if bytecode == "0x":
        die("empty bytecode: is the contract abstract or an interface?")
    return bytecode


def sign(bytecode: str, private_key: str) -> str:
    return run(["cast", "wallet", "sign", "--private-key", private_key, bytecode])


def request(method: str, url: str, body=None) -> dict:
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode()
        headers["content-type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        die(f"server answered {exc.code}: {exc.read().decode(errors='replace')}")
    except urllib.error.URLError as exc:
        die(f"cannot reach {url}: {exc.reason}")


def wait_for_result(url: str, submission_id: str) -> None:
    while True:
        status = request("GET", f"{url}/submissions/{submission_id}")["status"]
        state = status["state"]
        if state == "done":
            edge = int(status["mean_edge"]) / 10**18
            print(f"done: mean edge {edge:.2f} Y over {status['n_simulations']} simulations")
            return
        if state == "failed":
            die(f"failed: {status['error']}")
        time.sleep(POLL_SECONDS)


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("bytecode", help="forge artifact JSON, a file with hex bytecode, or the hex itself")
    parser.add_argument("-u", "--url", default=os.environ.get("AMM_URL", "http://localhost:3000"))
    parser.add_argument("-w", "--wait", action="store_true", help="wait for the benchmark and print the score")
    args = parser.parse_args()

    author = os.environ.get("AMM_AUTHOR") or die("set AMM_AUTHOR to your display name")
    private_key = os.environ.get("AMM_PRIVATE_KEY") or die("set AMM_PRIVATE_KEY (cast wallet new)")
    url = args.url.rstrip("/")

    bytecode = load_bytecode(args.bytecode)
    signature = sign(bytecode, private_key)
    body = {"author": author, "bytecode": bytecode, "signature": signature}
    submission = request("POST", f"{url}/submissions", body)

    print(f"submitted {submission['id']} as {submission['author']}")
    print(f"status: {url}/submissions/{submission['id']}")
    if args.wait:
        wait_for_result(url, submission["id"])


if __name__ == "__main__":
    main()
