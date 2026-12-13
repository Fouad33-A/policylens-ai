"""Optional developer test: needs preinstalled Playwright and Chromium."""
import subprocess,sys,time,json,tempfile,os
from pathlib import Path
from playwright.sync_api import sync_playwright
p=subprocess.Popen([sys.executable,'-m','policylens','serve','--port','18765'],stdout=subprocess.PIPE,text=True)
try:
    assert 'http://' in p.stdout.readline()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://127.0.0.1:18765/?utm_source=chatgpt.com');assert page.locator('#localSettings').is_visible() and page.locator('#cloudSettings').is_hidden() and page.locator('#hostedNotice').is_hidden();print('PASS local mode visibility and query-string navigation');page.click('#demo');page.wait_for_function("document.querySelector('#candidate').value.includes('telemetry_t')")
        page.click('#assess');page.wait_for_function("document.querySelector('#results').innerText.includes('SC-01')");assert 'INCOMPLETE' in page.locator('#results').inner_text();print('PASS unapproved assessment')
        page.check('#approved');page.click('#assess');page.wait_for_function("document.querySelector('#results').innerText.includes('Release: BLOCK')");print('PASS approved regression detected')
        page.click('#sample');page.wait_for_function("document.querySelector('#proposed').value.includes('corrected')");page.click('#repair');page.wait_for_function("document.querySelector('#repairResults').innerText.includes('CONTRACTS SATISFIED')");assert 'Release: INCOMPLETE' in page.locator('#repairResults').inner_text();print('PASS isolated correction and native gate')
        with page.expect_download() as info:page.click('#download')
        d=info.value;assert json.loads(Path(d.path()).read_text())['resolved']==['SC-01','SC-02'];print('PASS evidence JSON download')
        with page.expect_download() as info:page.click('#html')
        report=Path(info.value.path()).read_text();assert 'Native compiler: NOT VERIFIED' in report and 'native validation not established' not in report and 'Complete machine-readable evidence' in report;print('PASS HTML report download')
        page.screenshot(path='evidence/workbench-desktop.png',full_page=True)
        page.fill('#requirements','changed intent');assert not page.is_checked('#approved') and page.is_disabled('#download');print('PASS changed intent invalidates approval')
        page.fill('#candidate','type a; unsupported;');assert not page.is_checked('#approved') and page.is_disabled('#download');print('PASS stale approval and export cleared')
        page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');print('PASS mobile layout no horizontal overflow')
        assert not errors,errors;print('PASS no browser JS exceptions');browser.close()
finally:p.terminate();p.wait(timeout=5)
