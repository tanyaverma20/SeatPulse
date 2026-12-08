"""Simulate permission and camera frames in Chromium. No physical device is involved."""

import base64
import os
import qrcode
from qrcode.image.svg import SvgPathImage
from playwright.sync_api import sync_playwright, expect
from audit_server import demo_server

FAKE_CAMERA = """
(() => {
  Object.defineProperty(window,'BarcodeDetector',{value:undefined,configurable:true});
  window.cameraAudit={mode:'denied',tracks:[],image:null};
  window.setAuditFrame=async function(svg) {
    const image=new Image();
    image.src='data:image/svg+xml;base64,'+svg;
    await image.decode();
    window.cameraAudit.image=image;
  };
  Object.defineProperty(navigator.mediaDevices,'getUserMedia',{value:async () => {
    const state=window.cameraAudit;
    if(state.mode==='denied')throw new DOMException('Denied by test','NotAllowedError');
    if(state.mode==='pending')await new Promise(resolve=>state.release=resolve);
    const canvas=document.createElement('canvas');
    canvas.width=canvas.height=320;
    const ctx=canvas.getContext('2d');
    ctx.imageSmoothingEnabled=false;
    const stream=canvas.captureStream(15),track=stream.getVideoTracks()[0];
    state.tracks.push(track);
    const timer=setInterval(()=>{
      if(track.readyState==='ended'){clearInterval(timer);return}
      ctx.fillStyle='white';ctx.fillRect(0,0,320,320);
      if(state.image)ctx.drawImage(state.image,0,0,320,320);
    },50);
    return stream;
  }});
})();
"""


def run():
    with demo_server() as url, sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH") or None
        )
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.add_init_script(FAKE_CAMERA)
        page.goto(url)
        page.get_by_label("Email", exact=True).fill("staff@seatpulse.demo")
        page.get_by_label("Password", exact=True).fill("DemoSeat!2026")
        page.get_by_role("button", name="Sign in").click()
        expect(page.get_by_role("heading", name="PulseIQ")).to_be_visible()
        r = page.request.post(
            url + "/api/reserve",
            data=dict(session_id=2, name="Camera QA", email="camera@example.com"),
        )
        assert r.ok
        rid = r.json()["id"]
        assert page.request.post(
            url + "/api/transition", data=dict(id=rid, status="Confirmed")
        ).ok
        payload = page.request.post(url + "/api/pass", data={"id": rid}).json()
        page.get_by_role("navigation", name="Workspace").get_by_role(
            "button", name="Registrations"
        ).click()

        def open_scan():
            page.get_by_role("button", name="Scan pass").click()
            return page.get_by_role("dialog", name="Check in with PulsePass")

        dialog = open_scan()
        field = dialog.get_by_label("Pass code")
        expect(field).to_be_focused()
        dialog.get_by_role("button", name="Use camera").click()
        expect(dialog.get_by_role("status")).to_contain_text("Camera permission denied")
        expect(field).to_be_editable()
        assert page.evaluate("cameraAudit.tracks.length") == 0
        page.keyboard.press("Escape")

        page.evaluate("cameraAudit.mode='pending'")
        dialog = open_scan()
        dialog.get_by_role("button", name="Use camera").click()
        page.wait_for_function("typeof cameraAudit.release === 'function'")
        page.keyboard.press("Escape")
        page.evaluate("cameraAudit.release()")
        page.wait_for_function(
            "cameraAudit.tracks.length===1 && cameraAudit.tracks[0].readyState==='ended'"
        )

        page.evaluate("cameraAudit.mode='stream'")
        invalid = qrcode.make("not a PulsePass", image_factory=SvgPathImage).to_string()
        page.evaluate("setAuditFrame", base64.b64encode(invalid).decode())
        dialog = open_scan()
        dialog.get_by_role("button", name="Use camera").click()
        expect(dialog.get_by_role("status")).to_contain_text(
            "not a PulsePass", timeout=12000
        )
        expect(dialog.get_by_label("Pass code")).to_have_value("")
        page.evaluate("setAuditFrame", payload["qr"])
        expect(dialog.get_by_role("status")).to_contain_text(
            "Code captured", timeout=12000
        )
        expect(dialog.get_by_label("Pass code")).to_have_value(payload["code"])
        page.wait_for_function("cameraAudit.tracks[1].readyState==='ended'")
        dialog.get_by_role("button", name="Check in", exact=True).click()
        expect(dialog).not_to_be_visible()
        expect(page.locator("#announcement")).to_have_text("Camera QA checked in")
        replay = page.request.post(
            url + "/api/checkin-pass", data={"code": payload["code"]}
        )
        assert replay.status == 400

        page.evaluate("cameraAudit.image=null")
        dialog = open_scan()
        dialog.get_by_role("button", name="Use camera").click()
        page.wait_for_function(
            "cameraAudit.tracks.length===3 && cameraAudit.tracks[2].readyState==='live'"
        )
        page.keyboard.press("Escape")
        page.wait_for_function("cameraAudit.tracks[2].readyState==='ended'")
        browser.close()
    print(
        "SIMULATED CAMERA PASS: denied permission, late permission, real QR frame decoding without native support, unrelated QR, duplicate redemption and track shutdown."
    )


if __name__ == "__main__":
    run()
