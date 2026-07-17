import time
from browser.browser_agent import (
    open_url,
    click_text,
    type_text,
    start_browser
)

print(open_url("https://github.com"))

time.sleep(3)

print(click_text("Sign in"))

time.sleep(2)

print(type_text("#login_field", "vishnu@example.com"))

time.sleep(2)

page = start_browser()

page.screenshot(path="github_test.png")

print("Screenshot Saved")