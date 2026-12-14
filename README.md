# 03. AI Website Chatbot Using RAG

> Give it a URL — get a chatbot trained on that website, plus an embeddable widget.

![Level](https://img.shields.io/badge/level-Beginner-blue) ![Estimated time](https://img.shields.io/badge/estimated%20time-5--6%20days-orange) ![Status](https://img.shields.io/badge/status-not%20started-lightgrey)

**Project 3 of 10** in the *RAG Learning Roadmap* — a series of practical Retrieval-Augmented Generation projects built on one consistent architecture, going from beginner to expert.

## Overview

A chatbot that learns from any public website. Users provide a URL; the app crawls the site, extracts and cleans content, indexes it, and creates an AI chatbot that answers using that website's information.

## Features

- [ ] Website URL submission
- [ ] Webpage crawling and scraping
- [ ] Extract website content
- [ ] Crawl internal links
- [ ] Generate embeddings
- [ ] Website-specific chatbot
- [ ] Embeddable chat widget

## What you will learn

Web scraping, crawling, content cleaning, indexing, retrieval.

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 15/16, React, TypeScript |
| UI | Tailwind CSS, shadcn/ui |
| Backend | Python, FastAPI |
| LLM | OpenAI API, Gemini |
| Database | PostgreSQL |
| Auth | NextAuth / Auth.js |
| Deployment | Docker, AWS EC2 |
| Vector DB | Qdrant (one collection per site) |
| RAG | LlamaIndex |
| Crawler | httpx + BeautifulSoup / Playwright, trafilatura |

## Architecture

```
Next.js Frontend (React · TypeScript · Tailwind · shadcn/ui)
        │  REST / SSE
        ▼
FastAPI Backend (Auth · REST APIs · background jobs)
        │
        ▼
RAG Pipeline:  Document Loader → Chunking → Embeddings → Retrieval → Reranking → LLM
        │                                         │
        ▼                                         ▼
PostgreSQL (app data)              Qdrant (vector storage)
                                   LLM providers: OpenAI · Gemini
```

Primary RAG framework for this project: **LlamaIndex**.

## Suggested API endpoints

- POST /api/sites — submit URL and start crawl
- GET /api/sites/{id} — crawl status/progress
- GET /api/sites
- POST /api/sites/{id}/recrawl
- POST /api/sites/{id}/chat — chat with that site's bot
- GET /api/sites/{id}/embed — embed snippet
- GET /widget.js — embeddable widget script

## Suggested database tables

- users
- sites (url, status, pages_crawled, collection_name)
- pages (site_id, url, title, content_hash)
- chat_sessions
- messages

## Suggested folder structure

```
rag-03-website-chatbot/
├── frontend/                # Next.js app
│   ├── app/
│   ├── components/
│   └── lib/
├── backend/                 # FastAPI app
│   ├── app/
│   │   ├── api/             # routers
│   │   ├── core/            # config, security
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # business logic
│   │   └── rag/             # loaders, chunkers, embeddings, retrievers, prompts
│   ├── tests/
│   └── requirements.txt
├── docker-compose.yml
├── .env.example
└── README.md
```

## Implementation milestones

1. [ ] Crawler: sitemap + internal links, depth/limit, robots.txt respect
2. [ ] Content cleaning (strip nav/footer/boilerplate) and dedupe
3. [ ] Chunk + embed into Qdrant per-site collection
4. [ ] Site-scoped chat endpoint with source URLs
5. [ ] Embeddable JS widget (iframe / script tag)
6. [ ] Background jobs and crawl progress UI

## Stretch goals

- [ ] Scheduled re-crawl with change detection
- [ ] JS-rendered pages via Playwright
- [ ] Per-site widget theming

## Getting started

```bash
# 1. Clone
git clone https://github.com/Rakesh69/rag-03-website-chatbot.git
cd rag-03-website-chatbot

# 2. Configure environment
cp .env.example .env     # add OPENAI_API_KEY, GEMINI_API_KEY, DATABASE_URL, AUTH_SECRET

# 3. Run everything
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API docs: http://localhost:8000/docs

## Environment variables

| Variable | Description |
| --- | --- |
| `OPENAI_API_KEY` | OpenAI API key |
| `GEMINI_API_KEY` | Google Gemini API key |
| `DATABASE_URL` | PostgreSQL connection string |
| `AUTH_SECRET` | Auth.js secret |
| `NEXTAUTH_URL` | Frontend URL |

## Deployment (Docker + AWS EC2)

1. Launch an EC2 instance (Ubuntu) and install Docker + Docker Compose.
2. Clone the repo and create a production `.env`.
3. Run `docker compose -f docker-compose.prod.yml up -d --build`.
4. Put Nginx/Caddy in front for HTTPS and open ports 80/443 in the security group.

## Definition of done

- [ ] All features above are implemented and working end to end
- [ ] Authentication in place
- [ ] Dockerized (`docker compose up` works from a clean clone)
- [ ] Basic tests for the RAG pipeline and API
- [ ] README updated with screenshots/GIF demo and architecture notes
- [ ] Deployed (optional but recommended)

## RAG Learning Roadmap

| # | Project | Level | Estimated time | Link |
| --- | --- | --- | --- | --- |
| 1 | AI PDF Chat Application | Beginner | 4–5 days | [repo](https://github.com/Rakesh69/rag-01-pdf-chat) |
| 2 | AI Knowledge Base & Documentation Assistant | Beginner | 4–5 days | [repo](https://github.com/Rakesh69/rag-02-knowledge-base-assistant) |
| 3 | **AI Website Chatbot Using RAG** | Beginner | 5–6 days | [repo](https://github.com/Rakesh69/rag-03-website-chatbot) |
| 4 | AI Customer Support Agent Using RAG | Intermediate | 7–10 days | [repo](https://github.com/Rakesh69/rag-04-customer-support-agent) |
| 5 | AI SQL Database Assistant Using RAG | Intermediate | 7–8 days | [repo](https://github.com/Rakesh69/rag-05-sql-database-assistant) |
| 6 | AI Research Paper Assistant | Intermediate | 7–10 days | [repo](https://github.com/Rakesh69/rag-06-research-paper-assistant) |
| 7 | Multi-Tenant Enterprise RAG Platform | Advanced | 10–14 days | [repo](https://github.com/Rakesh69/rag-07-multi-tenant-enterprise-platform) |
| 8 | Agentic RAG Research Assistant | Advanced | 10–14 days | [repo](https://github.com/Rakesh69/rag-08-agentic-research-assistant) |
| 9 | Advanced RAG Evaluation & Optimization Platform | Advanced | 7–10 days | [repo](https://github.com/Rakesh69/rag-09-evaluation-optimization-platform) |
| 10 | Enterprise Multimodal RAG Platform | Expert | 15–20 days | [repo](https://github.com/Rakesh69/rag-10-multimodal-enterprise-platform) |

**Total estimated duration:** 76–102 days at ~2–3 hours/day.

⬅️ Previous: [02. AI Knowledge Base & Documentation Assistant](https://github.com/Rakesh69/rag-02-knowledge-base-assistant)  |  Next: [04. AI Customer Support Agent Using RAG](https://github.com/Rakesh69/rag-04-customer-support-agent) ➡️
