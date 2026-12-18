# Website Chatbot

Crawl one public website, then let visitors ask questions that can only be answered from the pages that were indexed. Every reply cites the page it came from, or says when the site does not cover the question.

Beginner project in the RAG set. FastAPI, Next.js, and Postgres with pgvector. Ports are **3010 / 8010 / 5435** so it can run beside the knowledge-base app.

The console is where you add a site, crawl it, and shape the widget. Visitors never sign in. They talk to a snippet that carries a public site key.

## Screenshots

### Home

The product page. One host, a visitor key, and an answerer that runs before you add an API key.

![Home](docs/screenshots/home.png)

### Sign in

Accounts are for the console only. Sign-in is a card on the soft violet page.

![Sign in](docs/screenshots/sign-in.png)

### Sites

Each site has its own crawl and widget key. **Load sample site** indexes the bundled Marlow Instruments pages without using the network.

![Sites](docs/screenshots/sites.png)

### Indexed pages

After a crawl (or the sample load) you see every stored page, a word count, and when it was fetched. Status is `idle`, `crawling`, `ready`, or `error`.

![Indexed pages](docs/screenshots/pages.png)

### Widget and a cited answer

The right-hand preview is the same chat visitors get. Suggested questions are chips. The answer quotes the page and links it as a source. The accent color is the send button and the launcher, not the whole console.

![Widget with a cited answer](docs/screenshots/widget.png)

The embed snippet, copied from that page:

```html
<script src="http://localhost:3010/widget.js" data-site="YOUR_PUBLIC_KEY" async></script>
```

Paste it before `</body>` on the site you crawled. The script loads a small iframe from this console. Closed, it is a round **Ask** button. Open, it grows to the chat panel.

### Questions visitors asked

Every visitor message is stored on the site, including ones sent from the preview. Open a row to read the thread.

![Visitor questions](docs/screenshots/questions.png)

### Dark mode

The same screens with the dark theme. The control in the top bar, on the sign-in page, and at the bottom of the sidebar switches it. The choice is stored in the browser. Until you pick one, the console follows the system theme. The widget preview follows it too. The site accent stays on the send button.

![Home in dark mode](docs/screenshots/home-dark.png)

![Sign in in dark mode](docs/screenshots/sign-in-dark.png)

![Sites in dark mode](docs/screenshots/sites-dark.png)

![Widget in dark mode](docs/screenshots/widget-dark.png)

### Phone

Under about 680px the sidebar becomes a top bar, the feature cards stack, and tables turn into labeled rows so nothing is cut off the side of the screen.

![Home on a phone](docs/screenshots/home-phone.png)

![Sites on a phone](docs/screenshots/sites-phone.png)

![Indexed pages on a phone](docs/screenshots/pages-phone.png)

The phone layout uses the same theme control.

![Sites on a phone in dark mode](docs/screenshots/sites-phone-dark.png)

### API docs

Interactive OpenAPI at `http://localhost:8010/docs` once the API is running.

![API documentation](docs/screenshots/api-docs.png)

## Features

### Crawl

| | |
| --- | --- |
| One host | Links that leave the start URL's host are ignored. `www` and the bare host are different hosts. |
| Caps | Page count (1–100, default 25) and link depth (0–4, default 2). |
| HTML only | PDF, image, font, and script links are skipped. |
| `noindex` | A page with `<meta name="robots" content="noindex">` is not stored. Links on it can still be followed. |
| Private addresses | Loopback, private, link-local, and reserved addresses are refused, including after a redirect. Set `CRAWL_ALLOW_PRIVATE=true` only to crawl localhost. |
| Unchanged pages | A page whose text has not changed is not embedded again. |
| Tracking params | `utm_*`, `gclid`, and `fbclid` are stripped so they do not create duplicate pages. |
| Background | `POST /api/sites/{id}/crawl` returns 202. The console polls until the status leaves `crawling`. |

### Answers

| | |
| --- | --- |
| Chunks | Each page is split into overlapping passages (800 characters, 100 overlap). The page title is kept on every chunk. |
| Retrieval | The question is embedded and pgvector returns the nearest passages for that site (cosine, top 4). |
| Cutoff | Passages under `MIN_SIMILARITY` (default 0.18) are dropped. |
| Demo answerer | Default. Quotes the sentences that share the most words with the question and appends `[1]`. No API key. It does not know synonyms: "price" will not match "cost" unless both words are on the page. |
| OpenAI | Set `LLM_PROVIDER=openai` and `EMBEDDING_PROVIDER=openai`. The model may only use the retrieved passages and must cite them. |
| Empty index | The reply is "This site isn't indexed yet, so I can't answer from it." |
| Nothing relevant | The reply is "I couldn't find that on this site." |
| History | The visitor message, the answer, and the source pages are stored. |

### Widget

| | |
| --- | --- |
| Public key | Visitors call `/api/widget/{public_key}`. They do not have an account. |
| Settings | Bot name, greeting, accent (`#rrggbb`), and up to four suggested questions. |
| Preview | The site page embeds the same widget you ship. |
| Rate limit | 30 messages a minute per site key. |

### Console

| | |
| --- | --- |
| Theme | Light or dark, from the sun or moon control. Stored in the browser under `wc.theme`. With no choice saved, it follows the system. |
| Narrow screens | The sidebar becomes a top bar. Tables stack into labeled rows. The widget preview uses the full width. |

### Account

| | |
| --- | --- |
| Register and sign in | JWT bearer token, stored in the browser. |
| Ownership | A site belongs to the account that created it. Another account gets 404. |
| Registration | `ALLOW_REGISTRATION=false` closes sign-up. Existing accounts can still sign in. |

## How a question is answered

1. The widget sends the question and, after the first reply, a conversation id.
2. The question is embedded. Demo mode uses a hashing bag-of-words. OpenAI uses `text-embedding-3-small` at 384 dimensions. Pages were already split into overlapping chunks when they were indexed.
3. pgvector returns the nearest passages for that site only.
4. Passages below the similarity cutoff are dropped.
5. The demo answerer quotes up to two overlapping sentences and cites them. OpenAI writes a short answer from the same passages.
6. The turn is saved and returned with `{ title, url, excerpt }` for each source.

```
visitor question
  → embed
  → nearest passages (this site only)
  → drop weak matches
  → quote or generate, with [1], [2]
  → store the turn
```

## Sample site

`backend/sample-site/` is a small instrument company, Marlow Instruments. **Load sample site** indexes it for the signed-in account. These questions hit:

- What does the MS-200 cost?
- Do you ship outside the US?
- How long is the warranty?
- When is support open?

A question the pages do not cover, such as "Do you sell espresso machines?", comes back as not found.

## Run it

```bash
cd website-chatbot
cp .env.example .env
docker compose up -d db

cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8010
```

In another shell:

```bash
cd website-chatbot/frontend
npm install
npm run dev
```

Open http://localhost:3010, create an account, and load the sample site. API docs are at http://localhost:8010/docs.

`docker compose up --build` starts the database, the API, and the console together. The browser still calls the API at `NEXT_PUBLIC_API_URL` (default `http://localhost:8010`).

## Configuration

Copy `.env.example` to `.env`. The settings that change behavior:

| Variable | Default | What it does |
| --- | --- | --- |
| `LLM_PROVIDER` | `demo` | `demo` or `openai` |
| `EMBEDDING_PROVIDER` | `demo` | `demo` or `openai` |
| `OPENAI_API_KEY` | empty | Required when either provider is `openai` |
| `EMBEDDING_DIMENSIONS` | `384` | Must stay 384 unless you add a migration |
| `DATABASE_URL` | local Postgres on port 5435 | `postgresql://postgres:postgres@localhost:5435/website_chatbot` |
| `ENVIRONMENT` | `development` | Set `production` on a shared deploy. The API then refuses a placeholder or short `JWT_SECRET`. |
| `JWT_SECRET` | a dev placeholder | At least 32 random characters in production (`openssl rand -hex 32`) |
| `ALLOW_REGISTRATION` | `true` | Close sign-up when you are done creating accounts |
| `CORS_ORIGINS` | `["*"]` | Leave `*` if the snippet is embedded on another domain. Auth is a bearer token, not a cookie. |
| `CRAWL_ALLOW_PRIVATE` | `false` | Allow crawling localhost |
| `MIN_SIMILARITY` | `0.18` | Drop weaker passages |
| `WIDGET_RATE_LIMIT` | `30` | Widget messages per visitor address, per site, each minute |
| `AUTH_RATE_LIMIT` | `10` | Sign-in and sign-up attempts per address each minute |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8010` | Baked into the console at build time |

## API

Owner routes need `Authorization: Bearer <token>`. Widget routes need only the site key.

| Method | Path | Who |
| --- | --- | --- |
| GET | `/api/health`, `/api/health/ready` | public |
| POST | `/api/auth/register`, `/api/auth/login` | public |
| GET | `/api/auth/me` | owner |
| GET, POST | `/api/sites` | owner |
| POST | `/api/sites/sample` | owner, indexes Marlow |
| GET, PATCH, DELETE | `/api/sites/{id}` | owner |
| POST | `/api/sites/{id}/crawl` | owner, returns 202 |
| GET | `/api/sites/{id}/pages` | owner |
| GET | `/api/sites/{id}/crawls` | owner |
| GET | `/api/sites/{id}/conversations` | owner |
| GET | `/api/sites/{id}/conversations/{conversation_id}` | owner |
| GET | `/api/widget/{public_key}` | visitors, widget config |
| POST | `/api/widget/{public_key}/messages` | visitors, 30/minute |

A widget message:

```json
{ "message": "When is support open?", "conversation_id": null }
```

The response:

```json
{
  "conversation_id": 1,
  "answer": "Support is open weekdays from 8am to 5pm Central Time. [1]",
  "sources": [{ "title": "Support", "url": "https://…/support", "excerpt": "…" }]
}
```

Send `conversation_id` on the next message to keep the thread.

## Tests

```bash
cd website-chatbot/backend
source .venv/bin/activate
pytest --ignore=tests/test_api.py
ruff check .
```

Everything except `test_api.py` runs without Postgres. That covers URL normalization, the private-address check, crawling and the byte cap, HTML parsing, chunking, sample-page answers, settings validation, password and token handling, rate limiting and the security headers.

`tests/test_api.py` talks to a real database. It skips if nothing is listening on port 5435. Start the database first (`docker compose up -d db`), then run `pytest`. It registers an account, indexes the sample site, asks what the MS-200 costs, and checks that another account cannot read the site.

## Limits

- HTML only. The crawler does not log in, and it does not read PDFs. Only the first 1.5 MB of a page is read, and it is streamed so a huge page is never held in memory. A request that takes longer than 12 seconds is dropped. Pages with under 40 characters of text are not stored.
- It checks the address before each request, including redirects. That blocks the obvious private targets. It is not a full DNS-rebinding defense.
- `robots.txt` is not consulted. `noindex` meta tags are.
- The demo embedder has no synonyms. The sample pages keep each fact in one sentence so the obvious questions still hit.
- `EMBEDDING_DIMENSIONS` is fixed at 384 by the migration. Changing it needs a new migration and a re-index.
- The widget allows any origin because it is meant to be embedded.
- Rate limits live in process memory and key on the connecting address. Behind a proxy that is the proxy's address, and `X-Forwarded-For` is not trusted. Several API instances each keep their own counts.
