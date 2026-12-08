"""Optional Chromium end-to-end test. Run with python browser_check.py."""
import re, os, subprocess, sys, tempfile, time, urllib.request, socket
from playwright.sync_api import sync_playwright, expect

def run():
 with tempfile.TemporaryDirectory() as tmp:
  with socket.socket() as sock:
   sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
  url=f'http://127.0.0.1:{port}'
  server=subprocess.Popen([sys.executable,'app.py'],env={**os.environ,'DEMO_MODE':'1','DB_PATH':tmp+'/test.db','PORT':str(port)},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  try:
   for _ in range(100):
    try: urllib.request.urlopen(url+'/health',timeout=1); break
    except OSError: time.sleep(.1)
   with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':900},accept_downloads=True); errors=[]; page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(url)
    def login(role):
     page.locator('[name=email]').fill(role+'@seatpulse.demo');page.locator('[name=password]').fill('DemoSeat!2026');page.get_by_role('button',name='Sign in').click();expect(page.get_by_role('heading',name='Event command centre')).to_be_visible()
    def nav(name): page.locator('nav').get_by_role('button',name=re.compile('^'+re.escape(name))).click()
    login('organizer'); expect(page.get_by_text('Future of FinTech',exact=True)).to_be_visible(); nav('Alerts');page.get_by_role('button',name='Dismiss').click();expect(page.get_by_text('No active capacity alerts.')).to_be_visible()
    nav('Events');page.get_by_role('button',name='Open sessions').click();expect(page.get_by_role('heading',name='Future of FinTech')).to_be_visible()
    page.get_by_role('button',name='Create event').count() # view already open
    page.get_by_role('button',name='New session').click();dlg=page.locator('dialog');dlg.locator('[name=title]').fill('Browser QA');dlg.locator('[name=start_time]').fill('2026-12-08T11:00');dlg.locator('[name=location]').fill('Room QA');dlg.locator('[name=capacity]').fill('2');dlg.get_by_role('button',name='Save').click();expect(page.get_by_role('heading',name='Browser QA')).to_be_visible();expect(dlg).not_to_be_visible()
    card=page.locator('section').filter(has=page.get_by_role('heading',name='Browser QA'));card.get_by_role('button',name='Reserve seat').click();dlg.locator('[name=name]').fill('Browser Attendee');dlg.locator('[name=email]').fill('browser@example.com');dlg.get_by_role('button',name='Save').click();expect(dlg).not_to_be_visible();expect(card.get_by_text('1/2')).to_be_visible();card.get_by_role('button',name='Attendees').click();expect(page.get_by_text('Browser Attendee',exact=True)).to_be_visible();page.get_by_role('button',name='Confirmed',exact=True).click();expect(page.get_by_role('button',name='Checked In',exact=True)).to_be_visible();page.get_by_role('button',name='Checked In',exact=True).click();expect(page.locator('tbody .pill').get_by_text('Checked In',exact=True)).to_be_visible();page.get_by_role('button',name='Timeline').click();expect(dlg.get_by_text('Confirmed → Checked In')).to_be_visible();dlg.locator('[name=note]').fill('Browser verified');dlg.get_by_role('button',name='Append note').click();expect(dlg.get_by_text('Browser verified')).to_be_visible();dlg.get_by_role('button',name='Close').click()
    nav('Events');page.get_by_role('button',name='Open sessions').click();card=page.locator('section').filter(has=page.get_by_role('heading',name='Browser QA'));with_download=page.expect_download()
    with with_download as download: card.get_by_role('link',name='Export CSV').click()
    assert 'browser@example.com' in download.value.path().read_text()
    card.get_by_role('button',name='Assign staff').click();dlg.get_by_role('button',name='Assign',exact=True).click();expect(dlg.get_by_role('button',name='Remove')).to_be_visible();dlg.get_by_role('button',name='Close').click()
    page.get_by_role('button',name='Sign out').click();login('staff');nav('Events');expect(page.get_by_role('heading',name='My assigned sessions')).to_be_visible();expect(page.get_by_role('heading',name='Browser QA')).to_be_visible();assert page.get_by_role('button',name='Create event').count()==0;assert page.get_by_role('button',name='Delete',exact=True).count()==0
    page.set_viewport_size({'width':390,'height':844});expect(page.get_by_role('heading',name='My assigned sessions')).to_be_visible();assert not errors,errors
    browser.close();print('PASS: Chromium organizer/staff workflow, alert, creation, lifecycle, history, export, assignment and mobile render')
  finally: server.terminate();server.wait(timeout=10)
if __name__=='__main__':run()
