"""Optional Chromium end-to-end test. Run with python browser_check.py."""

from pathlib import Path
import re, os, subprocess, sys, tempfile, time, urllib.request, socket
from playwright.sync_api import sync_playwright, expect


def run():
    with tempfile.TemporaryDirectory() as tmp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
        env.update(DEMO_MODE="1", DB_PATH=tmp + "/test.db", PORT=str(port))
        pg_url = os.getenv("SEATPULSE_BROWSER_DATABASE_URL")
        if pg_url:
            from urllib.parse import urlsplit
            from database import connect

            if urlsplit(pg_url).path != "/seatpulse_browser_test":
                raise ValueError("Use a new seatpulse_browser_test database")
            with connect(pg_url) as connection:
                if connection.execute("SELECT id FROM users LIMIT 1").fetchone():
                    raise ValueError("Browser test requires an empty users table")
            env["DATABASE_URL"] = pg_url
        server = subprocess.Popen(
            [sys.executable, "app.py"],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            for _ in range(100):
                try:
                    urllib.request.urlopen(url + "/health", timeout=1)
                    break
                except OSError:
                    time.sleep(0.1)
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    executable_path=os.getenv("CHROMIUM_PATH") or None,
                    args=["--no-sandbox"],
                )
                page = browser.new_page(
                    viewport={"width": 1440, "height": 900}, accept_downloads=True
                )
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))

                def capture(name):
                    folder = os.getenv("QA_SCREENSHOTS")
                    if folder:
                        Path(folder).mkdir(parents=True, exist_ok=True)
                        page.screenshot(path=str(Path(folder) / (name + ".png")))

                page.goto(url)
                expect(page.get_by_label("Password")).to_be_visible()
                capture("01-login")

                def login(role):
                    page.locator("[name=email]").fill(role + "@seatpulse.demo")
                    page.locator("[name=password]").fill("DemoSeat!2026")
                    page.get_by_role("button", name="Sign in").click()
                    expect(
                        page.get_by_role("heading", name="Event command centre")
                    ).to_be_visible()

                def nav(name):
                    page.locator("nav").get_by_role(
                        "button", name=re.compile("^" + re.escape(name))
                    ).click()

                page.keyboard.press("Tab")
                expect(page.get_by_role("link", name="Skip to content")).to_be_focused()
                page.keyboard.press("Enter")
                expect(page.get_by_role("main")).to_be_focused()
                expect(page.get_by_label("Email", exact=True)).to_be_visible()
                expect(page.get_by_label("Password", exact=True)).to_be_visible()
                login("organizer")
                expect(page.get_by_role("navigation", name="Workspace")).to_be_visible()
                assert page.evaluate(r"""() => {
                    const lum = c => c.match(/\d+/g).slice(0,3).map(Number).map(n => {
                        const v=n/255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;
                    }).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
                    const pairs=[['header strong','header'],['header small','header'],['main .muted','body'],['main button.primary','main button.primary']];
                    return pairs.every(([fg,bg])=>{
                        const foreground=lum(getComputedStyle(document.querySelector(fg)).color);
                        const background=lum(getComputedStyle(document.querySelector(bg)).backgroundColor);
                        return (Math.max(foreground,background)+.05)/(Math.min(foreground,background)+.05)>=4.5;
                    });
                }""")

                expect(page.get_by_role("heading", name="PulseIQ")).to_be_visible()
                capture("02-dashboard")
                fintech = page.locator("section").filter(
                    has=page.get_by_role("heading", name="Future of FinTech")
                )
                fintech.get_by_role("button", name="Join waitlist").click()
                queue_dialog = page.locator("dialog")
                queue_dialog.get_by_label("Attendee name").fill("Waiting attendee")
                queue_dialog.get_by_label("Attendee email").fill("waiting@example.com")
                queue_dialog.get_by_role("button", name="Save").click()
                expect(queue_dialog).not_to_be_visible()
                fintech.get_by_role("button", name="Waitlist", exact=True).click()
                expect(
                    queue_dialog.get_by_text("Queue position 1", exact=False)
                ).to_be_visible()
                expect(
                    page.get_by_role("dialog", name="Session waitlist")
                ).to_be_visible()
                capture("10-waitlist")
                page.keyboard.press("Escape")
                expect(queue_dialog).not_to_be_visible()
                expect(
                    fintech.get_by_role("button", name="Waitlist", exact=True)
                ).to_be_focused()
                expect(
                    page.get_by_text("Future of FinTech", exact=True)
                ).to_be_visible()
                nav("Alerts")
                capture("03-alerts")
                page.get_by_role("button", name="Dismiss").click()
                expect(page.get_by_text("No active capacity alerts.")).to_be_visible()
                nav("Events")
                capture("04-events")
                page.get_by_role("button", name="Create event").click()
                dlg = page.locator("dialog")
                for field, value in {
                    "name": "Review workshop",
                    "description": "Operations rehearsal",
                    "start_date": "2026-12-08",
                    "end_date": "2026-12-09",
                    "venue": "North Hall",
                }.items():
                    dlg.locator(f"[name={field}]").fill(value)
                dlg.get_by_role("button", name="Save").click()
                event = page.locator("section").filter(
                    has=page.get_by_role("heading", name="Review workshop")
                )
                event.get_by_role("button", name="Edit").click()
                dlg.locator("[name=venue]").fill("East Hall")
                dlg.get_by_role("button", name="Save").click()
                expect(event.get_by_text(re.compile("East Hall"))).to_be_visible()
                event.get_by_role("button", name="Archive").click()
                expect(event).to_have_count(0)
                page.get_by_role("button", name="Show archived").click()
                event.get_by_role("button", name="Restore").click()
                expect(event).to_have_count(0)
                page.get_by_role("button", name="Show active").click()
                event.get_by_role("button", name="Open sessions").click()
                expect(page.get_by_text("No sessions scheduled.")).to_be_visible()
                capture("05-event-detail")
                page.get_by_role("button", name="New session").click()
                dlg = page.locator("dialog")
                dlg.locator("[name=title]").fill("Browser QA")
                dlg.locator("[name=start_time]").fill("2026-12-08T11:00")
                dlg.locator("[name=location]").fill("Room QA")
                dlg.locator("[name=capacity]").fill("2")
                dlg.get_by_role("button", name="Save").click()
                expect(page.get_by_role("heading", name="Browser QA")).to_be_visible()
                expect(dlg).not_to_be_visible()
                card = page.locator("section").filter(
                    has=page.get_by_role("heading", name="Browser QA")
                )
                card.get_by_role("button", name="Reserve seat").click()
                dlg.locator("[name=name]").fill("Browser Attendee")
                dlg.locator("[name=email]").fill("browser@example.com")
                dlg.get_by_role("button", name="Save").click()
                expect(dlg).not_to_be_visible()
                expect(card.get_by_text("1/2")).to_be_visible()
                card.get_by_role("button", name="Attendees").click()
                expect(page.get_by_text("Browser Attendee", exact=True)).to_be_visible()
                page.get_by_role("button", name="Confirmed", exact=True).click()
                expect(
                    page.get_by_role("button", name="Checked In", exact=True)
                ).to_be_visible()
                page.get_by_role("button", name="Checked In", exact=True).click()
                expect(
                    page.locator("tbody .pill").filter(has_text="Checked In")
                ).to_be_visible()
                capture("06-directory")
                page.get_by_role("button", name="Timeline").click()
                expect(dlg.get_by_text("Confirmed → Checked In")).to_be_visible()
                dlg.locator("[name=note]").fill("Browser verified")
                dlg.get_by_role("button", name="Append note").click()
                expect(dlg.get_by_text("Browser verified")).to_be_visible()
                capture("07-timeline")
                dlg.get_by_role("button", name="Close").click()
                nav("Events")
                event.get_by_role("button", name="Open sessions").click()
                card = page.locator("section").filter(
                    has=page.get_by_role("heading", name="Browser QA")
                )
                with_download = page.expect_download()
                with with_download as download:
                    card.get_by_role("link", name="Export CSV").click()
                assert "browser@example.com" in download.value.path().read_text()
                card.get_by_role("button", name="Assign staff").click()
                dlg.get_by_role("button", name="Assign", exact=True).click()
                expect(dlg.get_by_role("button", name="Remove")).to_be_visible()
                dlg.get_by_role("button", name="Close").click()
                card.get_by_role("button", name="Import CSV").click()
                dlg.locator("input[type=file]").set_input_files(
                    {
                        "name": "review.csv",
                        "mimeType": "text/csv",
                        "buffer": b"name,email\nSecond,second@example.com\nDuplicate,SECOND@example.com\nInvalid,bad\nOverflow,overflow@example.com",
                    }
                )
                dlg.get_by_role("button", name="Import", exact=True).click()
                expect(dlg.locator("#report")).to_contain_text(
                    "Created: 1 · Duplicate: 1 · Invalid: 2"
                )
                capture("08-import")
                dlg.get_by_role("button", name="Close").click()
                nav("Alerts")
                expect(page.get_by_role("heading", name="Browser QA")).to_be_visible()
                page.get_by_role("button", name="Sign out").click()
                login("staff")
                nav("Events")
                expect(
                    page.get_by_role("heading", name="My assigned sessions")
                ).to_be_visible()
                expect(page.get_by_role("heading", name="Browser QA")).to_be_visible()
                assert page.get_by_role("button", name="Create event").count() == 0
                assert (
                    page.get_by_role("button", name="Delete", exact=True).count() == 0
                )
                page.set_viewport_size({"width": 390, "height": 844})
                expect(
                    page.get_by_role("heading", name="My assigned sessions")
                ).to_be_visible()
                capture("09-assigned-mobile")
                for view_name in ("Dashboard", "Registrations", "Alerts", "Events"):
                    nav(view_name)
                    heading = {
                        "Dashboard": "Event command centre",
                        "Registrations": "Attendee directory",
                        "Alerts": "Capacity alerts",
                        "Events": "My assigned sessions",
                    }[view_name]
                    expect(
                        page.get_by_role("heading", name=heading, exact=True)
                    ).to_be_visible()
                    assert page.evaluate(
                        "document.documentElement.scrollWidth <= innerWidth"
                    ), view_name
                    capture("mobile-" + view_name)
                card.get_by_role("button", name="Attendees").click()
                page.get_by_label("Search attendee name or email").fill(
                    "second@example.com"
                )
                page.get_by_role("button", name="Apply").click()
                expect(page.locator("tbody tr")).to_have_count(1)
                page.get_by_role("button", name="Cancelled", exact=True).click()
                expect(page.locator("tbody .pill")).to_have_text("Cancelled")
                nav("Events")
                card.get_by_role("button", name="Reserve seat").click()
                dlg.get_by_label("Attendee name").fill("Door guest")
                dlg.get_by_label("Attendee email").fill("walkin@example.com")
                dlg.get_by_role("button", name="Save").click()
                expect(dlg).not_to_be_visible()
                card.get_by_role("button", name="Attendees").click()
                guest = page.locator("tbody tr").filter(has_text="walkin@example.com")
                guest.get_by_role("button", name="Confirmed", exact=True).click()
                page.once("dialog", lambda dialog: dialog.accept())
                guest.get_by_role("button", name="Issue pass").click()
                expect(
                    dlg.get_by_role("img", name="Attendee check-in QR code")
                ).to_be_visible()
                code = dlg.get_by_label("Manual code").input_value()
                dlg.get_by_role("button", name="Close").click()
                page.get_by_role("button", name="Scan pass").click()
                expect(
                    page.get_by_role("dialog", name="Check in with PulsePass")
                ).to_be_visible()
                expect(dlg.get_by_label("Pass code")).to_be_focused()
                capture("11-mobile-pulsepass")
                dlg.get_by_label("Pass code").fill(code)
                dlg.get_by_role("button", name="Check in", exact=True).click()
                expect(dlg).not_to_be_visible()
                expect(guest.locator(".pill")).to_have_text("Checked In")
                assert not errors, errors
                browser.close()
                print(
                    "PASS: Chromium organizer/staff workflow, alert, creation, lifecycle, history, export, assignment and mobile render"
                )
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    run()
