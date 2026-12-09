"""WCAG 2.2 A/AA axe coverage for the main views and available role dialogs."""

import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from audit_server import demo_server

AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]


def run():
    engine = Path(os.environ["AXE_CORE_JS"]).resolve()
    evidence = []
    with demo_server() as url, sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH") or None
        )
        for width in (1440, 320):
            for role in ("organizer", "staff"):
                context = browser.new_context(
                    viewport={"width": width, "height": 900}, reduced_motion="reduce"
                )
                page = context.new_page()
                page.goto(url)
                page.add_script_tag(path=str(engine))

                def check(name):
                    findings = page.evaluate(
                        "(tags) => axe.run({runOnly:{type:'tag',values:tags}})",
                        AXE_TAGS,
                    )
                    record = dict(
                        width=width,
                        role=role,
                        view=name,
                        violations=[
                            dict(
                                rule=item["id"],
                                targets=[node["target"] for node in item["nodes"]],
                            )
                            for item in findings["violations"]
                        ],
                        incomplete=[item["id"] for item in findings["incomplete"]],
                    )
                    evidence.append(record)
                    assert page.evaluate(
                        "document.documentElement.scrollWidth <= innerWidth"
                    ), (width, role, name, "horizontal overflow")

                def nav(name, heading):
                    page.locator("nav").get_by_role(
                        "button", name=name, exact=name != "Alerts"
                    ).click()
                    expect(
                        page.get_by_role("heading", name=heading, exact=True)
                    ).to_be_visible()

                def modal(trigger, name, confirm=False):
                    if confirm:
                        page.once("dialog", lambda dialog: dialog.accept())
                    trigger.click()
                    box = page.get_by_role("dialog")
                    expect(
                        box.get_by_role("heading", name=name, exact=True)
                    ).to_be_visible()
                    check(name)
                    page.keyboard.press("Escape")
                    expect(box).not_to_be_visible()

                check("Sign in")
                page.keyboard.press("Tab")
                expect(page.get_by_role("link", name="Skip to content")).to_be_focused()
                page.keyboard.press("Enter")
                expect(page.get_by_role("main")).to_be_focused()
                page.get_by_role("button", name="Sign in").click()
                expect(page.get_by_label("Email", exact=True)).to_be_focused()
                assert page.locator("input[name=email]:invalid").count() == 1
                page.get_by_label("Email", exact=True).fill(role + "@seatpulse.demo")
                page.get_by_label("Password", exact=True).fill("DemoSeat!2026")
                page.get_by_role("button", name="Sign in").click()
                expect(
                    page.get_by_role("heading", name="Event command centre")
                ).to_be_visible()
                check("Dashboard")
                if width == 1440:
                    page.evaluate("document.documentElement.style.zoom = '2'")
                    check("Dashboard at 200% CSS zoom")
                    page.evaluate("document.documentElement.style.zoom = ''")
                if os.getenv("AUDIT_BASELINE") != "1":
                    assert page.evaluate("""() => [...document.querySelectorAll('button, a.download, summary')]
                        .filter(el => el.getClientRects().length)
                        .every(el => {const r=el.getBoundingClientRect(); return r.height>=24 && r.width>=24})"""), (
                        width,
                        role,
                        "targets",
                    )

                full = page.locator("section").filter(
                    has=page.get_by_role(
                        "heading", name="Future of FinTech", exact=True
                    )
                )
                open_card = page.locator("section").filter(
                    has=page.get_by_role("heading", name="AI in Enterprise", exact=True)
                )
                modal(full.get_by_role("button", name="Join waitlist"), "Join waitlist")
                modal(
                    open_card.get_by_role("button", name="Reserve seat"),
                    "Reserve a seat",
                )
                if role == "organizer":
                    modal(
                        full.get_by_role("button", name="Waitlist", exact=True),
                        "Session waitlist",
                    )
                    modal(
                        open_card.get_by_role("button", name="Assign staff"),
                        "Assign check-in staff",
                    )
                    modal(
                        open_card.get_by_role("button", name="Import CSV"),
                        "Import attendees",
                    )
                    modal(
                        open_card.get_by_role("button", name="Edit", exact=True),
                        "Edit session",
                    )
                nav("Alerts", "Capacity alerts")
                check("Capacity alerts")
                nav(
                    "Events",
                    "Events" if role == "organizer" else "My assigned sessions",
                )
                check("Events")
                if role == "organizer":
                    modal(
                        page.get_by_role("button", name="Create event"), "Create event"
                    )
                    modal(
                        page.locator("main")
                        .get_by_role("button", name="Edit", exact=True)
                        .first,
                        "Edit event",
                    )
                    page.locator("main").get_by_role(
                        "button", name="Open sessions"
                    ).first.click()
                    expect(
                        page.get_by_role(
                            "heading", name="Nexus Business Summit", exact=True
                        )
                    ).to_be_visible()
                    check("Event detail")
                    modal(
                        page.get_by_role("button", name="New session"), "Create session"
                    )
                response = context.request.post(
                    url + "/api/reserve",
                    data=dict(
                        session_id=2,
                        name="Audit attendee",
                        email=f"axe-{width}-{role}@example.com",
                    ),
                )
                assert response.ok
                rid = response.json()["id"]
                assert context.request.post(
                    url + "/api/transition", data=dict(id=rid, status="Confirmed")
                ).ok
                nav("Registrations", "Attendee directory")
                check("Directory")
                row = page.get_by_role("row").filter(
                    has_text=f"axe-{width}-{role}@example.com"
                )
                assert page.get_by_role("columnheader", name="Status").count() == 1
                modal(
                    row.get_by_role("button", name="Timeline"),
                    "Immutable attendee timeline",
                )
                modal(
                    row.get_by_role("button", name="Issue pass"),
                    "Attendee check-in pass",
                    confirm=True,
                )
                modal(
                    page.get_by_role("button", name="Scan pass"),
                    "Check in with PulsePass",
                )
                context.close()
        browser.close()
    failures = [record for record in evidence if record["violations"]]
    output = os.getenv("AXE_REPORT")
    if output:
        Path(output).write_text(json.dumps(evidence, indent=2), encoding="utf8")
    print(
        f"axe-core: {len(evidence)} states, {len(failures)} with violations, {sum(len(r['violations']) for r in evidence)} rule findings"
    )
    for r in failures:
        print(r["width"], r["role"], r["view"], r["violations"])
    return bool(failures) and os.getenv("AUDIT_BASELINE") != "1"


if __name__ == "__main__":
    raise SystemExit(run())
