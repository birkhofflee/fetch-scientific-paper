# Fetch Scientific Paper 🔬

An MCP (Model Context Protocol) server that enables MCP clients to access **paywalled scientific papers** through your **institutional login** (Shibboleth/SAML SSO, EZProxy).

> **How it works:** When you ask your agent to find or read a paper, this tool authenticates to journal portals using your university credentials (via a browser popup), then fetches the full text of papers you have institutional access to.

> [!TIP]
> **Politecnico di Milano:** To use the university proxy instead of browser login, set `POLIMI_PROXY_USER` and `POLIMI_PROXY_PASSWORD` in the MCP server’s environment, then call `configure_institution(name="Politecnico di Milano")` once. The gateway uses the proxy for sites listed in [Polimi’s proxy configuration](http://wpad.polimi.it/wpad.dat).

## Supported Portals

| Portal | Key | Publisher |
|--------|-----|-----------|
| ACS Publications | `acs` | American Chemical Society |
| SciFinder-n | `scifinder` | CAS |
| ScienceDirect | `elsevier` | Elsevier |
| Springer / Nature | `springer` | Springer Nature |
| Wiley Online Library | `wiley` | Wiley |
| IEEE Xplore | `ieee` | IEEE |
| JSTOR | `jstor` | JSTOR |
| PubMed Central | `pmc` | NIH / NLM |

## Prerequisites

- **Python 3.10+**
- **uv** (Python package manager): `pip install uv`
- A valid **institutional login** (university SSO credentials)

## Quick Setup

### 1. Install Dependencies

```bash
cd fetch-scientific-paper
uv sync
```

### 2. Install Playwright Browsers

```bash
uv run playwright install chromium
```

### 3. Connect your agent

In any MCP client that supports local **stdio** servers, set the command to `uv`
and the arguments to `--directory`, the absolute path to this checkout, `run`,
and `fetch-scientific-paper`. For clients that use `mcpServers` JSON:

```json
{
  "mcpServers": {
    "fetch-scientific-paper": {
      "command": "uv",
      "args": [
        "--directory",
        "/absolute/path/to/fetch-scientific-paper",
        "run",
        "fetch-scientific-paper"
      ]
    }
  }
}
```

Reload the client and ask it to call `list_portals` to verify the connection.

## Usage Examples

### First-Time Setup

```
You: "Configure my institution — I'm at MIT"
Agent: [Calls configure_institution with name="MIT", wayf_name="Massachusetts Institute of Technology"]

You: "Log me into ACS Publications"  
Agent: [Calls authenticate_portal("acs")]
→ A browser window opens → You complete your university SSO login → Session is saved
```

### Searching Papers

```
You: "Search ACS for papers about lithium-ion battery cathodes published recently"
Agent: [Calls search_papers("acs", "lithium-ion battery cathode materials")]
→ Returns formatted search results with titles, authors, DOIs
```

### Reading a Paper

```
You: "Fetch the full text of DOI 10.1021/jacs.3c12345"
Agent: [Calls fetch_paper("acs", doi="10.1021/jacs.3c12345")]
→ Downloads and extracts the full paper text for your agent to read and discuss
```

### Checking Session

```
You: "Is my ACS session still active?"
Agent: [Calls check_session("acs")]
→ Reports session status and age
```

## Available Tools

| Tool | Description |
|------|-------------|
| `list_portals` | Shows all portals and your login status for each |
| `authenticate_portal` | Opens browser for institutional SSO login |
| `check_session` | Verifies if a session is still valid |
| `search_papers` | Searches for papers by keywords, title, etc. |
| `fetch_paper` | Downloads and extracts full paper text (via DOI or URL) |
| `configure_institution` | Sets up your institution name, EZProxy URL, WAYF name |

## How Authentication Works

```
┌─────────────┐    ┌──────────────┐    ┌────────────────┐    ┌──────────────┐
│  MCP client  │───▶│  MCP Server  │───▶│  Playwright    │───▶│  Publisher   │
│  (asks for   │    │  (manages    │    │  Browser       │    │  Login Page  │
│   a paper)   │    │   sessions)  │    │  (visible)     │    │  (SSO/SAML)  │
└─────────────┘    └──────────────┘    └────────────────┘    └──────────────┘
                                              │                       │
                                              │    ┌──────────────┐   │
                                              └───▶│  Your Univ.  │◀──┘
                                                   │  IdP (SSO)   │
                                                   └──────────────┘
                                                          │
                                                   You enter your
                                                   credentials here
```

1. Your agent calls `authenticate_portal` → a **real browser window** opens
2. The browser navigates to the publisher's institutional login
3. You're redirected to your university's SSO page (Shibboleth/SAML)
4. **You enter your credentials** in the browser
5. After successful login, the tool captures the session cookies
6. Cookies are **encrypted** and stored locally in `~/.fetch-scientific-paper/sessions/`
7. Subsequent requests use these cookies — no browser needed until they expire

## Security Notes

- **No credentials stored**: Only session cookies are saved, never your password
- **Encrypted storage**: Cookies are encrypted with a machine-local key (Fernet)
- **Session expiry**: Sessions follow your institution's expiry policy (typically 8–24h)
- **Local only**: All data stays on your machine in `~/.fetch-scientific-paper/`

## Configuration

Optional: create `~/.fetch-scientific-paper/config.json`:

```json
{
  "institution": {
    "name": "MIT",
    "ezproxy_url": "https://ezproxy.library.mit.edu/login",
    "wayf_institution_name": "Massachusetts Institute of Technology"
  },
  "rate_limit_seconds": 1.0,
  "max_content_length": 100000,
  "browser_timeout_seconds": 300
}
```

To keep settings and encrypted sessions from an earlier installation, set
`FETCH_SCIENTIFIC_PAPER_DATA_DIR` in the server environment to the absolute path
of your existing data directory (previously `~/.claude-research` by default).
Update the server command and checkout path in your client as shown above.

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Browser doesn't open | Run `uv run playwright install chromium` |
| Login times out | Increase `browser_timeout_seconds` in config |
| Session expired quickly | Your institution may have short session limits; re-authenticate |
| Paper text is empty | Some publishers serve content via JavaScript — try the PDF version |
| "Access denied" error | Re-authenticate with `authenticate_portal` |

## License

MIT
