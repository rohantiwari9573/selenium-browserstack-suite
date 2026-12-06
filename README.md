# selenium-browserstack-suite

[![Tests](https://github.com/rohantiwari9573/selenium-browserstack-suite/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/rohantiwari9573/selenium-browserstack-suite/actions/workflows/tests.yml)

UI test automation for the [Sauce Demo](https://www.saucedemo.com) shop, built with
**Python, Selenium 4 and Pytest** using the **Page Object Model**. The same tests run:

- **locally** in Chrome or Firefox (headed or headless),
- **on BrowserStack** across 5 desktop and real mobile platforms, in parallel,
- **in CI** on GitHub Actions and Jenkins, with HTML reports and failure screenshots.

## What is tested

| Area      | Tests |
|-----------|-------|
| Login     | valid login, locked-out user, missing username/password, wrong password, a known `problem_user` bug (`xfail`) |
| Inventory | 6 products shown; sort A→Z, Z→A, price low→high, high→low |
| Cart      | add one or several items, badge count, remove from inventory page and from cart page |
| Checkout  | full end-to-end purchase with total verification; missing first name / last name / postal code errors |
| Logout    | returns to login, inventory is protected after logout |

Markers: `smoke` (fast critical path), `regression` (everything), `e2e` (complete purchase).

## Results

Last full BrowserStack run: 110 sessions across 5 platforms (Chrome/Firefox on Windows 11, Safari on macOS, real Galaxy S23 and iPhone 15) — 105 passed, 5 expected failures, 6m 24s with 5 parallel sessions.

## Project structure

```
selenium-browserstack-suite/
├── .github/workflows/tests.yml  # GitHub Actions: local-chrome + browserstack jobs
├── config/
│   ├── platforms.json           # BrowserStack browser/OS/device matrix
│   └── settings.py              # base URL, timeouts, test users
├── jenkins/
│   ├── Dockerfile               # Jenkins LTS + Python 3 + Google Chrome
│   └── docker-compose.yml       # one-command local Jenkins
├── pages/                       # Page Objects
│   ├── base_page.py             # explicit-wait helpers (no time.sleep anywhere)
│   ├── login_page.py
│   ├── inventory_page.py
│   ├── cart_page.py
│   └── checkout_page.py
├── tests/
│   ├── test_login.py
│   ├── test_inventory.py
│   ├── test_cart.py
│   ├── test_checkout.py
│   └── test_logout.py
├── conftest.py                  # CLI options, driver fixture, BrowserStack, screenshots
├── pytest.ini                   # markers + default HTML report
├── Jenkinsfile                  # declarative pipeline
├── requirements.txt             # pinned dependencies
└── .env.example                 # template for BrowserStack credentials
```

## Run locally

Requires Python 3.11+ and Chrome (or Firefox). Drivers are downloaded automatically by Selenium Manager.

```bash
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt

pytest                              # all tests, Chrome with a visible window
pytest --headless                   # no window (what CI does)
pytest --browser firefox --headless # Firefox
pytest -m smoke --headless          # only smoke tests
pytest tests/test_cart.py -v        # one file, verbose
```

The report is written to `reports/report.html` (a single self-contained file). Screenshots of
failed tests go to `reports/screenshots/` and are also embedded in the report.

## Run on BrowserStack

1. Copy `.env.example` to `.env` and fill in your username and access key from
   <https://www.browserstack.com/accounts/settings>. `.env` is git-ignored.
2. Run:

```bash
pytest --run-on browserstack            # every test x 5 platforms, one at a time
pytest --run-on browserstack -n 5       # 5 sessions in parallel
pytest --run-on browserstack -m smoke -n 5
```

Each test runs once per platform in `config/platforms.json` (test IDs look like
`test_complete_purchase[iphone15-safari]`). Results appear in the
[Automate dashboard](https://automate.browserstack.com/) under project
`selenium-browserstack-suite`, grouped into one build per run, with each session marked passed/failed.

### BrowserStack API helper

`tools/browserstack_api.py` talks to the Automate REST API with the credentials from `.env`
(never printed):

```bash
python tools/browserstack_api.py plan       # your plan's parallel session limit -> max value for -n
python tools/browserstack_api.py validate   # check every entry in platforms.json really exists
python tools/browserstack_api.py builds     # latest builds and their status
python tools/browserstack_api.py sessions   # every session of the latest build, with failure reasons
```

## Run in parallel

Parallelism comes from **pytest-xdist**: `-n N` starts N worker processes, each with its own
browser. It works in both modes:

```bash
pytest --headless -n 4               # 4 local Chrome instances
pytest --run-on browserstack -n 5    # 5 BrowserStack sessions
```

Tests can run in any order because each one gets a fresh browser (function-scoped
`driver` fixture) and doesn't depend on another test. On BrowserStack, keep `-n` at or
below your plan's parallel-session limit, or extra sessions queue.

## GitHub Actions and secrets

`.github/workflows/tests.yml` has two jobs:

- **local-chrome**: every push and PR; headless Chrome on Ubuntu; uploads report + screenshots as artifacts.
- **browserstack**: manual only (*Actions → Tests → Run workflow*, or `gh workflow run tests.yml`),
  so pushes don't use up BrowserStack minutes. Runs with `-n 5` and skips cleanly if the secrets aren't set.

Add the secrets once:

- **Web UI**: repo → *Settings* → *Secrets and variables* → *Actions* → *New repository secret*,
  and create `BROWSERSTACK_USERNAME` and `BROWSERSTACK_ACCESS_KEY`.
- **CLI**: run `gh secret set BROWSERSTACK_USERNAME` and `gh secret set BROWSERSTACK_ACCESS_KEY`.
  Each command prompts for the value, so it doesn't end up in your shell history.

## Jenkins in Docker

```bash
cd jenkins
docker compose up -d --build
docker compose exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

1. Open <http://localhost:8080>, paste the password, choose **Install suggested plugins**, create an admin user.
2. Add the credential: *Manage Jenkins → Credentials → System → Global credentials → Add Credentials*,
   kind **Username with password**, username = BrowserStack username, password = access key,
   **ID = `browserstack-creds`**.
3. Create the job: *New Item → Pipeline*. Under *Pipeline*, choose **Pipeline script from SCM**,
   SCM **Git**, repository URL `https://github.com/rohantiwari9573/selenium-browserstack-suite.git`,
   branch `*/main`, script path `Jenkinsfile`.
4. **Build Now**. After the first build, the button becomes **Build with Parameters**: untick
   `RUN_BROWSERSTACK` to run only the local smoke stage. Reports appear under **Test Reports**
   on the build page, and `reports/**` is archived.

Stop it with `docker compose down`. Add `-v` to also delete Jenkins data.

## Troubleshooting

**`SessionNotCreatedException` / "session not created" / driver errors (local)**
Selenium Manager needs internet access the first time to download the driver. Update
Chrome/Firefox. Behind a proxy, set `HTTPS_PROXY`. In Docker, Chrome also needs `--no-sandbox` and a
larger `/dev/shm` (both already handled here).

**`SessionNotCreatedException` on BrowserStack**
Usually a capability BrowserStack doesn't recognise, e.g. a misspelt `deviceName` or an
`osVersion` that doesn't exist for that device. Check the combination with the
[capability generator](https://www.browserstack.com/automate/capabilities) and fix
`config/platforms.json`.

**401 Unauthorized / "Authorization required"**
The username or access key is wrong, or still has the `.env.example` placeholders. The access
key is not your account password. In CI, check the secret names match exactly.

**`TimeoutException` / flaky tests**
Every wait here is an explicit `WebDriverWait`, so a timeout means the condition never became
true. Look at the failure screenshot in the report first. Real mobile devices are slower, so
raise `DEFAULT_TIMEOUT` (e.g. `DEFAULT_TIMEOUT=20` in `.env`). Don't fix flakiness with `time.sleep`:
wait for the specific condition the next step depends on (see `add_to_cart`, which waits for the
button to change to "Remove").

**Passes on desktop, times out on real phones**
Responsive layouts hide or swap elements on small screens. Here, saucedemo hides the sort
label ("Name (A to Z)") on phones, so a wait on that text never succeeded. Wait on state that
exists on every layout (the `<select>`'s value) rather than on decorative text.

**`StaleElementReferenceException`**
The page re-rendered and replaced the element you were holding (React does this after
sorting). Look the element up again inside the wait, and pass
`ignored_exceptions=[StaleElementReferenceException]` to `WebDriverWait`; see `InventoryPage.sort_by`.

**`NameResolutionError` / `ConnectionResetError 10054` against `hub.browserstack.com`**
Your machine lost its network or DNS mid-run, not a test bug. The BrowserStack sessions then
end as `TIMEOUT` (idle) on the dashboard. Rerun only what broke with `pytest --run-on browserstack -n 5 --lf`.

**Testing a site that isn't public (localhost, staging behind a VPN)**
BrowserStack's cloud browsers can't reach `localhost` or your private network. Use
[BrowserStack Local](https://www.browserstack.com/docs/automate/selenium/local-testing): run the
`BrowserStackLocal` binary with your access key, and add `"local": "true"` to `bstack:options` in
`conftest.py`.

**Jenkins shows a blank HTML report**
Jenkins' Content-Security-Policy blocks the report's inline CSS/JS. `docker-compose.yml` already
relaxes it with `-Dhudson.model.DirectoryBrowserSupport.CSP=`. On another Jenkins, set that property.

**Too many parallel sessions / sessions queued**
Lower `-n` to match your BrowserStack plan's parallel limit.

## What I learned

_(Edit this section in your own words.)_

- Page Object Model keeps locators out of tests: when the UI changes, one file changes.
- Explicit waits make tests fast *and* stable; fixed sleeps make them slow *and* flaky.
- `webdriver.Remote` + capabilities is all it takes to move from a local browser to a cloud grid.
- Running against real mobile devices surfaces issues desktop browsers never show.
- …
