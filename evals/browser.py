"""Playwright + installed Chrome. Optional arguments: audio fixture folder, screenshot folder."""
import json
import sys
import wave
from pathlib import Path
from playwright.sync_api import sync_playwright

cases = json.loads(Path("evals/cases.json").read_text())
audio = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
flags = []
if audio:
    flags = ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
             f"--use-file-for-fake-audio-capture={audio / '03.wav'}%noloop",
             "--autoplay-policy=no-user-gesture-required"]
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=flags)
    page = browser.new_page(viewport={"width":1280,"height":800})
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type in ("error","warning") else None)
    page.add_init_script("""
        window.spoken = [];
        const nativeSpeak = speechSynthesis.speak.bind(speechSynthesis)
        speechSynthesis.speak = msg => {
            spoken.push(msg.text)
            msg.addEventListener('end',()=>window.finished=true)
            msg.addEventListener('error',e=>window.speechError=e.error)
            nativeSpeak(msg)
        }
    """)
    page.goto("http://127.0.0.1:8010/")
    assert page.title() == "GoAified / Helpdesk" and page.url.endswith(":8010/")
    page.get_by_text("How can I help?").wait_for()
    for width,height in [(1280,800),(390,844)]:
        page.set_viewport_size({"width":width,"height":height})
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        if len(sys.argv)>2:
            page.screenshot(path=str(Path(sys.argv[2])/f"{width}.png"))
    for label, expected in [("Request leave","HR-01"),("Check balance","12 days"),
                            ("Reset password","IT-01"),("Claim expenses","HR-02"),
                            ("IT","Mock IT ticket created"),("HR","Mock HR ticket created")]:
        page.get_by_role("button", name=label, exact=True).click()
        page.locator("article").filter(has_text=expected).wait_for(timeout=25000)
        page.locator("#back").click()
    for case in cases:
        page.fill("input",case["ask"])
        page.click("#send")
        page.wait_for_selector("#back")
        answer = page.inner_text("article")
        assert "Unable" not in answer and "@" not in answer
        page.click("#back")
        if audio:
            with wave.open(str(audio / (case["id"]+".wav"))) as w:
                assert (w.getframerate(),w.getnchannels(),w.getsampwidth()) == (16000,1,2)
                response = page.request.post("http://127.0.0.1:8010/voice",
                    data=w.readframes(w.getnframes()), headers={"Content-Type":"application/octet-stream"})
                assert response.ok and response.json()["answer"]==answer, (case["id"],response.text(),answer)
    if audio:
        print("10 speech files matched typed answers.")
        page.hover("#mic")
        page.mouse.down()
        page.get_by_text("Listening… Release to send.").wait_for(timeout=5000)
        page.wait_for_timeout(5500)
        page.mouse.up()
        page.wait_for_selector("#back")
        answer = page.inner_text("article")
        assert "12 days" in answer and page.evaluate("spoken")==[answer], answer
        page.wait_for_function("window.finished || window.speechError",timeout=15000)
        assert page.evaluate("!!window.finished"), page.evaluate("window.speechError")
        print("Chrome microphone fixture and native TTS completion passed.")
    assert not errors, errors
    print("Desktop/mobile layout, six shortcuts, all typed questions and console checks passed.")
    browser.close()
