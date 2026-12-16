"""Adapters from the existing file review views to the desktop controller."""
import base64
from pathlib import Path
import threading

from clean_types import Refuse
from client import Client


def result(response: dict) -> dict:
    if "error" in response:
        raise Refuse(response["error"])
    return response


class Files:
    def __init__(self, client: Client) -> None:
        self.client = client

    def inspect(self, path: Path, cancel: threading.Event, progress) -> dict:
        return result(self.client.call("inspect", path=str(path), timeout=78, cancel=cancel,
                                       progress=progress))["report"]


class Review:
    """Preview pixels cross the pipe. Candidate document bytes stay in the controller."""
    def __init__(self, client: Client, report: dict, sharing: bool, progress) -> None:
        self.client = client
        self.cancel = threading.Event()
        self.report = report
        self.progress = progress
        self.state = "new"
        self.blob = False
        self.eligible = False
        self.output = None
        self.receipt: dict = {}
        self.reason = ""
        state = result(client.call("purify_open", scan=report["scan_id"], sharing=sharing, timeout=2))
        self.plan, self.operation = state["plan"], state["operation"]

    def request(self, name: str, timeout: float = 36, **args) -> dict:
        return result(self.client.call(name, operation=self.operation, timeout=timeout, cancel=self.cancel,
                                       progress=lambda _, stage: self.progress(stage), **args))

    def preview(self, page: int, after: bool) -> dict:
        view = self.request("purify_preview", page=page, after=after)["view"]
        if "rgb" in view:
            view["rgb"] = base64.b64decode(view["rgb"], validate=True)
        return view

    def run(self, plan: dict) -> str:
        response = self.request("purify_run", timeout=155, plan=plan)
        self.plan = plan
        self.state, self.reason = response["state"], response["reason"]
        self.output, self.receipt = response["output"], response["receipt"]
        self.eligible = response["eligible"]
        self.blob = self.eligible
        return self.state

    def export(self, path: Path) -> bool:
        response = self.request("purify_export", timeout=68, path=str(path), sha=self.receipt["output_sha256"])
        self.state, self.receipt, self.reason = response["state"], response["receipt"], response["reason"]
        return response["ok"]

    def save_receipt(self, path: Path) -> None:
        self.request("purify_receipt", timeout=12, path=str(path))

    def close(self) -> None:
        self.cancel.clear()
        try:
            self.request("purify_close", timeout=2)
        except (Refuse, RuntimeError):
            pass
