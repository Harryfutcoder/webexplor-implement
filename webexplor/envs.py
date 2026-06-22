from __future__ import annotations

from .types import Action, Page, StepResult


class ToyWebEnvironment:
    """A tiny web app model for exercising the WebExplor algorithm.

    The interesting path is:
    home -> add owner -> fill first name -> fill last name -> submit -> report/delete
    """

    def __init__(self) -> None:
        self.location = "home"
        self.first_name = ""
        self.last_name = ""
        self.owners = 0

    def reset(self) -> Page:
        self.location = "home"
        self.first_name = ""
        self.last_name = ""
        return self._page()

    def step(self, action: Action) -> StepResult:
        failed = False
        message: str | None = None

        if action.id == "click:nav:add-owner":
            self.location = "add-owner"
        elif action.id == "click:nav:about":
            self.location = "about"
        elif self.location == "owners" and action.id == "click:nav:broken-report":
            self.location = "broken"
            failed = True
            message = "simulated JavaScript error: reportWidget is undefined"
        elif self.location == "add-owner" and action.id == "input:fill:first-name":
            self.first_name = action.value or "webexplor"
        elif self.location == "add-owner" and action.id == "input:fill:last-name":
            self.last_name = action.value or "tester"
        elif self.location == "add-owner" and action.id == "click:submit:owner":
            if self.first_name and self.last_name:
                self.owners += 1
                self.location = "owners"
        elif self.location == "owners" and action.id == "click:delete:owner":
            if self.owners > 0:
                self.owners -= 1
                self.location = "owner-deleted"
        elif action.id == "click:nav:home":
            self.location = "home"

        return StepResult(page=self._page(), failed=failed, failure_message=message)

    def _page(self) -> Page:
        if self.location == "home":
            return Page(
                url="toy://home",
                html="""
                <html><body>
                  <main>
                    <a data-action="nav:add-owner" href="/owners/new">Add owner</a>
                    <a data-action="nav:about" href="/about">About</a>
                  </main>
                </body></html>
                """,
            )
        if self.location == "add-owner":
            first_disabled = "disabled" if self.first_name else ""
            last_disabled = "disabled" if self.last_name else ""
            return Page(
                url="toy://owners/new",
                html=f"""
                <html><body>
                  <form>
                    <input data-action="fill:first-name" type="text" {first_disabled}>
                    <input data-action="fill:last-name" type="text" {last_disabled}>
                    <button data-action="submit:owner">Save</button>
                    <a data-action="nav:home" href="/">Home</a>
                  </form>
                </body></html>
                """,
            )
        if self.location == "owners":
            return Page(
                url="toy://owners",
                html=f"""
                <html><body>
                  <table><tr><td>{self.owners}</td></tr></table>
                  <button data-action="delete:owner">Delete</button>
                  <button data-action="nav:broken-report">Broken report</button>
                  <a data-action="nav:add-owner" href="/owners/new">Add another</a>
                  <a data-action="nav:home" href="/">Home</a>
                </body></html>
                """,
            )
        if self.location == "owner-deleted":
            return Page(
                url="toy://owners/deleted",
                html="""
                <html><body>
                  <p>Owner deleted</p>
                  <a data-action="nav:add-owner" href="/owners/new">Add owner</a>
                  <a data-action="nav:home" href="/">Home</a>
                </body></html>
                """,
            )
        if self.location == "about":
            return Page(
                url="toy://about",
                html="""
                <html><body>
                  <p>About this toy app</p>
                  <a data-action="nav:home" href="/">Home</a>
                </body></html>
                """,
            )
        return Page(
            url="toy://broken",
            html="""
            <html><body>
              <h1>Broken report</h1>
              <a data-action="nav:home" href="/">Home</a>
            </body></html>
            """,
        )
