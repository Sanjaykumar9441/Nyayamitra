# NyayaMitra AI — Claude Code Master Implementation Spec

> \*\*Read this file fully before writing any code.\*\* It combines two source documents into one specification, with nothing removed:
>
> - \*\*PART A — Complete Project Blueprint\*\* (product, features, stack, architecture, database, APIs, safety, roadmap, testing)
> - \*\*PART B — Website UI/UX Specification\*\* (design system, pages, components, flows, accessibility)
>
> \*\*Part 0 (this section)\*\* is the Claude Code operating guide. \*\*Part C\*\* (end of file) holds the build order, environment template and definition of done.

\---

# PART 0 — CLAUDE CODE OPERATING GUIDE

## 0.1 What you are building

NyayaMitra AI is a multilingual, source-grounded legal **information** and action-navigation platform for people in India. It is **not** a law firm, lawyer, court or government portal. Product promise: *Understand your issue → know your options → organize your information → prepare a draft → connect to appropriate help.*

## 0.2 Order of authority when instructions conflict

1. **Safety, privacy and "no invented law" rules** (Part A §4 and §12; Part B §13). These always win.
2. **MVP scope** (Part A §13). Build the MVP first. Anything marked *stretch* or *defer* is not built until the MVP acceptance criteria (Part A §20 and Part B §16) pass.
3. **Part A** for product, data, API and architecture decisions.
4. **Part B** for everything visual and interaction-related.
5. Part 0 and Part C for process.

If two parts truly contradict each other, stop and ask the user. Do not guess.

## 0.3 Working agreement

* **Build in the phases listed in Part C.** Finish and verify one phase before starting the next.
* **Run the app and the tests after each phase.** Report what works, what is mocked and what is missing.
* **Keep a `PROGRESS.md`** at the repo root: phase status, decisions taken, open questions. Update it at the end of each phase.
* **No API keys are available yet.** The user will add them later. Every external service (LLM, embeddings, speech, Supabase) must sit behind an adapter with a **mock/local implementation that works with no keys**, so the whole app runs end to end in demo mode. Switching to real services must need only environment variables.
* Never invent API keys, URLs, legal provisions, case citations, phone numbers or office addresses. Seed data must be clearly marked as **fictional demo data** unless sourced from an official portal listed in Part A §22.
* Ask the user before making a choice listed under Part A §21 "Open decisions" that is not defaulted below.

## 0.4 Defaults for the open decisions (change via config, not code)

|Decision|Default|
|-|-|
|Product name|NyayaMitra AI (working name)|
|Languages|English + Telugu at launch; Hindi is stretch; all UI text via translation files|
|Problem categories|Consumer grievance + RTI|
|Pilot geography|Andhra Pradesh (configurable; directory seed marked "unverified demo" until verified)|
|Accounts|Sign-in supported; guest mode with limits (no saving) enabled by a feature flag|
|AI provider|Behind an adapter; Gemini as first real provider, mock provider as default|
|Dark theme|Light + high-contrast first; dark theme optional|

## 0.5 Non-negotiable rules for every line of code

These come directly from Part A §4 and §12 and Part B §13. Treat them as acceptance tests.

1. **Information, not representation.** Show "information, not legal advice" labels in the UI, on every AI answer, draft and summary.
2. **No invented law.** Every legal claim in an AI answer must be backed by a retrieved source. Validate that each citation exists in the retrieved context and strip unsupported claims. If unverified, say so.
3. **Source transparency.** Show source title, issuing authority, provision, date and official link wherever available.
4. **Jurisdiction awareness.** Ask for state, district and dates when they change the answer.
5. **Human escalation and safe crisis handling.** Detect high-risk situations and show verified emergency/specialist resources instead of the routine flow.
6. **Privacy by design.** Collect minimum data; explicit consent before uploading, processing or sharing documents; user can view, export and delete their data.
7. **Never expose secrets** in frontend code. Service-role keys are backend-only. No sensitive data in URLs, logs or analytics.
8. **Authentication, ownership checks, input validation, rate limits and audit events on every endpoint.** Use row-level security.
9. **Treat uploaded files and retrieved text as untrusted data**, never as instructions (prompt-injection defense).
10. **Extracted dates are not legal deadlines.** Calculate a deadline only from a verified rule; show the rule, source and steps, otherwise label "needs human verification".
11. **Do not promise outcomes**, and never auto-submit anything to an authority in the MVP.
12. **Accessibility by default** (WCAG 2.2 AA), mobile-first, English and Telugu on every MVP screen.

## 0.6 Engineering conventions

* **Frontend:** Next.js (App Router) + TypeScript (`strict`), Tailwind CSS, shadcn/ui + Radix UI, Framer Motion, React Hook Form + Zod, TanStack Query, Leaflet + OpenStreetMap (lazy-loaded), `next-intl` for i18n.
* **Backend:** Python 3.11+, FastAPI, Pydantic models, async where useful. Base path `/api/v1`. OpenAPI docs enabled.
* **Data:** PostgreSQL via Supabase, pgvector (or FAISS locally), UUID primary keys, foreign keys, indexes, row-level security.
* **Documents:** PyMuPDF (digital PDFs), Tesseract (OCR), ReportLab (PDF export), python-docx (DOCX export).
* **Testing:** Pytest + HTTPX (backend), Vitest (components), Playwright (flows), axe (accessibility).
* **Quality gates:** lint + type-check + tests must pass before a phase is marked done.
* **Secrets:** `.env` files are git-ignored. Commit only `.env.example` with empty values.
* **Commits:** small, one logical change each, with clear messages.

## 0.7 Repository layout to create

```
nyayamitra/
├── CLAUDE.md                  # short pointer: "Read SPEC.md; follow Part 0 rules"
├── SPEC.md                    # this file
├── PROGRESS.md                # phase status, decisions, open questions
├── .env.example               # placeholders only (see Part C)
├── frontend/                  # Next.js app (see Part B §14 folder structure)
│   ├── app/                   # routes
│   ├── components/ui/         # shadcn primitives
│   ├── components/features/   # chat, intake, drafts, directory, workspace
│   ├── lib/                   # API client, utilities, adapters
│   ├── messages/              # en.json, te.json (hi.json later)
│   └── styles/tokens.css      # design tokens as CSS variables
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/v1/            # routers: chat, triage, documents, drafts, matters, tasks, legal\_aid, sources
│   │   ├── core/              # config, security, auth, rate limits, audit
│   │   ├── services/          # assistant, knowledge, documents, workspace, directory
│   │   ├── adapters/          # llm, embeddings, speech, storage (each with mock + real)
│   │   ├── models/            # Pydantic schemas
│   │   └── templates/         # RTI and consumer grievance templates (versioned, jurisdiction metadata)
│   └── tests/
├── supabase/migrations/       # SQL for Part A §10 tables + RLS policies
└── data/
    ├── legal\_sources/         # curated official-source records (metadata + text)
    └── directory/             # legal-aid seed data (marked demo/unverified until verified)
```

\---

# PART A — NyayaMitra AI Complete Project Blueprint

## Cover

⚖

**NYAYAMITRA AI**

*Your Rights. Your Language. Your Justice.*

**COMPLETE PROJECT BLUEPRINT**

Product requirements • Features • Innovations • Technology stack • Architecture • Database • APIs • Roadmap • Safety

Prepared as a hackathon and development planning document  
Version 1.0 | 24 November 2026

## How to use this document

This document consolidates the proposed product vision and feature set into an implementation-oriented specification. It distinguishes the full product vision from the recommended first-release scope. Treat the technology choices as recommendations, and re-check provider pricing, API limits, legal sources and applicable requirements before deployment.

Working name: NyayaMitra AI. Confirm name availability, trademark considerations and domain availability before public launch.

## 1\. Executive Summary

NyayaMitra AI is a proposed multilingual, AI-assisted legal information and access-to-justice platform for people in India. It is designed to help a person explain a problem in an Indian language, understand potentially relevant legal information, organize supporting material, prepare a draft document, identify an appropriate official channel, and find verified legal-aid resources.

The platform is not a law firm, lawyer, court, government portal, or substitute for professional legal advice. It should provide carefully sourced legal information, guided self-help, document preparation assistance, and safe referrals to official or qualified human support.

|**Product promise: Understand your issue → know your options → organize your information → prepare a draft → connect to appropriate help.**|
|-|

The project’s strongest differentiator is not a chatbot alone. It is the integration of multilingual problem intake, source-grounded legal explanations, document and evidence organization, a guided action plan, and human-assistance pathways in one accessible workspace.

## 2\. Vision, Mission and Goals

### Vision

Make reliable legal information and pathways to assistance easier to understand and access, regardless of a person’s preferred language or level of legal knowledge.

### Mission

Provide an accessible digital starting point for understanding common legal and civic problems, preparing information and draft documents, and reaching appropriate official or human support.

### Project goals

* Make legal information understandable through plain-language and multilingual explanations.
* Help users describe a problem without needing to know its legal category.
* Ground AI answers in current, traceable official sources wherever possible.
* Assist with structured drafts such as RTI requests, grievances and consumer complaints.
* Help users organize documents, evidence, events and dates.
* Guide users toward verified government services, legal services authorities and qualified human assistance.
* Protect sensitive information through privacy-by-design and secure handling.

## 3\. Target Users and Use Cases

* Citizens who need basic legal information but do not know where to start.
* People who prefer Telugu, Hindi, Tamil, Kannada, Malayalam, Bengali, Marathi or another supported language.
* Users with limited legal literacy or limited confidence using formal government websites.
* People preparing an RTI request, consumer grievance, workplace complaint or government-service representation.
* People who receive a legal notice, agreement, order or official letter and need a plain-language explanation.
* Students, community volunteers and legal-awareness educators using the learning centre.
* Users seeking information about free legal aid and official legal-services institutions.

### Example user journeys

* A Telugu-speaking user describes a delayed online order by voice, answers follow-up questions, receives a source-linked explanation and prepares a consumer grievance draft.
* A user uploads a rental agreement, receives a clause-by-clause plain-language summary and a list of questions to discuss with a lawyer.
* A user wants government information, answers a guided questionnaire and prepares an RTI application draft for review.
* A user receives a legal notice, extracts key dates and parties, creates a reminder for a date explicitly stated in the notice, and finds legal-aid contact information.

## 4\. Product Principles and Non-Negotiable Safeguards

* Information, not representation: Clearly distinguish general legal information from legal advice or representation.
* Source transparency: Show the source title, issuing authority, relevant provision, publication or update date where available, and official link.
* No invented law: If the system cannot verify a provision, case citation, deadline or procedure, it must say so rather than guess.
* Jurisdiction awareness: Ask for the state, district, relevant dates and other facts when they materially affect the answer.
* Human escalation: Route urgent, high-risk, disputed or complex matters to appropriate official services or qualified professionals.
* Privacy by design: Collect the minimum information needed; obtain consent before uploading, processing or sharing sensitive documents.
* User control: Let users view, export and delete their workspace data, subject to clearly explained retention and legal requirements.
* Accessible by default: Support keyboard navigation, screen readers, readable typography, high contrast and simple-language explanations.
* Do not promise outcomes: Never guarantee case success, legal eligibility, acceptance of a draft or resolution of a dispute.
* Safe crisis handling: For immediate danger or emergencies, prioritize appropriate emergency services rather than a routine chatbot workflow.

## 5\. Complete Feature Catalogue

### A. Intelligent multilingual legal assistant

* Text-based legal information chat.
* Language selection and automatic language detection, with user override.
* Initial language priorities: English, Telugu and Hindi; expand after quality testing.
* Speech-to-text input and text-to-speech responses where supported.
* Plain-language and step-by-step explanation modes.
* Context-aware follow-up questions within a user-selected matter.
* Relevant Acts, sections, rules, official guidance and links attached to answers.
* Related topics and next-step suggestions.
* Uncertainty indicators and explicit requests for missing facts.
* Conversation history with user-controlled saving and deletion.
* Safe refusal or referral for requests requiring individualized legal representation or unsafe actions.

### B. Legal problem intake and guided issue triage

* Free-text or voice description of the problem.
* Suggested categories: consumer, employment, property, family, cybercrime, banking, education, tenancy, government services, women's rights and other civic/legal topics.
* Adaptive follow-up questions based on the user's answers.
* Structured summary separating user-reported facts, assumptions and missing information.
* Jurisdiction and date collection when relevant.
* Urgency screening and escalation prompts.
* Potentially relevant legal pathways, clearly labelled as possibilities requiring verification.
* Personalized information checklist and recommended next steps.

### C. Legal document studio

* Guided drafting for RTI applications, consumer grievances, government representations, workplace complaints, police complaint drafts and legal-aid application assistance.
* Editable templates with clear fields and instructions.
* User-approved reuse of information from a case workspace.
* Draft generation in the selected language, with optional bilingual output.
* PDF and DOCX export.
* Document preview, revision history and download.
* Completeness checks for names, dates, addresses, facts, attachments and requested relief.
* Source and provision checks where legal references are included.
* Warnings for drafts that require review, signature, notarization, prescribed forms, filing fees or professional advice.
* Template version and jurisdiction metadata.

### D. Legal document scanner and explainer

* Upload supported PDF, image and text documents.
* OCR for scanned documents and text extraction for digital PDFs.
* Plain-language summary and clause-by-clause explanation.
* Extraction of parties, dates, amounts, addresses, obligations and document references.
* Highlight important clauses and terms for human review.
* Identify dates explicitly written in the document without automatically treating them as legal limitation periods.
* Generate questions to ask a lawyer or relevant authority.
* Translate extracted content while preserving access to the original.
* Display page references or text snippets supporting each extracted point.
* Warn when scan quality is poor, pages are missing or extraction is uncertain.

### E. Legal action navigator

* Convert an issue summary into a guided checklist.
* Show possible official channels and the purpose of each channel.
* List information and documents commonly needed, with source links where possible.
* Show actions as not started, in progress or completed.
* Allow users to add notes and official acknowledgement/reference numbers.
* Explain what the platform can and cannot do on the user's behalf.
* Do not submit forms, contact authorities or make legal decisions without explicit user action and supported integrations.

### F. Find legal aid and official services

* Directory of State Legal Services Authorities, District Legal Services Authorities and Taluk Legal Services Committees.
* Information about NALSA and applicable free legal-aid pathways.
* Links to official government grievance, consumer, cybercrime and RTI resources where relevant.
* Search by state, district and locality.
* Map view using OpenStreetMap and Leaflet.
* Verified address, phone, office hours and official website fields where reliable data is available.
* Last-verified date and source for directory entries.
* Eligibility information presented as guidance, with referral to the authority for confirmation.
* Human-support handoff or contact preparation, subject to user consent.

### G. Personal legal workspace

* Separate workspace for each issue or matter.
* Saved chats, issue summary, uploaded files and generated drafts.
* Evidence list, event timeline, notes and task checklist.
* Important dates and user-created reminders.
* Reference numbers and contact records.
* Search and filter across the user's own matters.
* Exportable case summary for the user or a lawyer.
* Sharing controls with explicit consent and revocable links where implemented.

### H. Evidence intelligence and timeline

* Upload receipts, screenshots, emails, PDFs, photographs and supported audio files.
* OCR and transcription to extract text.
* Extract candidate dates, amounts, names and events.
* Build a chronological timeline with links back to source files and page/region references where possible.
* Flag apparent inconsistencies for user review, not as proof of dishonesty.
* Identify potentially missing supporting material using configurable checklists.
* Generate a factual summary labelled as user-provided and unverified.
* Preserve original files; do not edit or overwrite source evidence.
* Provide clear file provenance and upload timestamps.

### I. Deadline and reminder intelligence

* Extract dates and deadlines explicitly stated in uploaded documents.
* Allow manual creation of reminders.
* Calculate a legal deadline only when the applicable rule, triggering event, jurisdiction, exclusions and date logic are verified.
* Show the rule/source and calculation steps for any calculated date.
* Mark uncertain dates as requiring human verification.
* Calendar and notification preferences.
* Never present an extracted date as a confirmed statutory limitation period without verification.

### J. Citizen legal awareness and learning centre

* Plain-language guides to constitutional rights, consumer rights, cyber safety, labour rights, tenancy, women's rights and other topics.
* RTI and public grievance learning guides.
* Scenario-based 'What should I do if…?' explainers.
* Quizzes, glossary and legal terminology explanations.
* Audio versions and multilingual content.
* Source links and last-reviewed dates on every guide.
* Learning content separated from personalized legal guidance.

### K. Advanced and differentiating features

* Voice-first guided journey from problem description to action checklist.
* Legal translation comparison showing original and translated text side by side.
* Low-bandwidth mode and caching of non-sensitive public guides.
* Scam-awareness assistant that identifies warning signs without declaring a message definitively fraudulent.
* Private legal vault with access controls and audit events.
* Human lawyer/legal-aid handoff with user-approved case summary.
* Old-law/new-law navigation with effective-date and historical applicability warnings.
* Smart form autofill using only user-approved workspace data.
* Accessibility mode with larger text, high contrast, keyboard and screen-reader support.
* Interactive legal knowledge graph linking topics, Acts, provisions, procedures and institutions.

## 6\. Signature Innovations and Product Differentiation

### Innovation 1: Tell Your Story → Get Your Legal Path

A user describes an issue in their preferred language. The system asks relevant questions, creates a structured issue summary, retrieves verified information, suggests possible official pathways and builds an editable action checklist. The user does not need to know the legal category in advance.

### Innovation 2: One connected legal matter workspace

Chat, source references, documents, extracted facts, evidence, event timeline, reminders and action steps are linked to one user-created matter. This reduces repeated explanations and fragmented records.

### Innovation 3: Evidence-to-timeline intelligence

The system extracts candidate events from user-provided files and assembles a traceable timeline. Each extracted item links back to its source. The platform labels all material as unverified user-provided information and does not make findings of fact.

### Innovation 4: Source-grounded multilingual legal explanations

The user can ask in one language and receive an explanation in another, while important legal terms, citations and official source links remain visible. Translation uncertainty is flagged rather than hidden.

### Innovation 5: AI-to-human assistance bridge

When a matter is urgent, complex or unsuitable for automated guidance, the system prepares a user-approved summary and points the user to verified legal services institutions or qualified human support.

Novelty statement: These are proposed product differentiators and an integrated design direction. They should not be marketed as globally unprecedented without a formal prior-art and competitor review.

## 7\. Recommended Technology Stack

### Frontend

|**Layer**|**Recommended technology**|**Purpose**|
|-|-|-|
|Web framework|Next.js + TypeScript|Routing, server rendering and application structure|
|Styling|Tailwind CSS|Responsive utility-first styling|
|UI components|shadcn/ui + Radix UI|Accessible reusable components|
|Animation|Framer Motion|Subtle transitions and guided interactions|
|Forms|React Hook Form + Zod|Validated user input|
|Data fetching|TanStack Query|API state and caching|
|Maps|Leaflet + OpenStreetMap|Legal-aid directory map|
|Charts|Recharts (optional)|Workspace summaries and activity|

### Backend and data

|**Layer**|**Recommended technology**|**Purpose**|
|-|-|-|
|API framework|Python + FastAPI|REST APIs, validation and AI orchestration|
|Database|PostgreSQL via Supabase|Users, matters, documents metadata and tasks|
|Authentication|Supabase Auth|Sign-in and session management|
|File storage|Supabase Storage or private object storage|Protected user uploads|
|Vector retrieval|pgvector or FAISS|Semantic retrieval for legal knowledge|
|Background jobs|Simple task queue initially; Celery/Redis later|OCR, indexing and long-running work|
|PDF extraction|PyMuPDF|Digital PDF text extraction|
|OCR|Tesseract initially|Scanned document text extraction|
|PDF creation|ReportLab|Generated PDF documents|
|DOCX creation|python-docx|Editable Word documents|

### AI and language

|**Capability**|**Options**|**Implementation guidance**|
|-|-|-|
|LLM|Gemini API or an appropriate hosted/open model|Keep provider behind an adapter; verify current pricing, quotas and data terms|
|RAG framework|Custom retrieval pipeline or LlamaIndex|Start simple; add framework only when useful|
|Embeddings|Multilingual sentence-transformer models|Evaluate Telugu and other target-language retrieval quality|
|Translation|Model translation; BHASHINI integration if eligible|Use human-reviewed legal terminology glossary|
|Speech recognition|Browser speech APIs or selected speech service|Test target-language accuracy and fallback paths|
|Text-to-speech|Browser or selected TTS service|Offer replay, speed control and text alternative|
|OCR/transcription|Tesseract and selected speech model|Keep source and confidence metadata|

### Deployment and developer tools

|**Area**|**Options**|
|-|-|
|Code hosting|GitHub|
|Frontend hosting|Vercel or another suitable host|
|Backend hosting|A free-tier host for prototype; production-grade managed service later|
|Monitoring|Structured logs and an error-monitoring service|
|Testing|Pytest, HTTPX, Playwright and Vitest|
|API documentation|FastAPI OpenAPI/Swagger|
|CI/CD|GitHub Actions|
|Design|Figma|
|Project tracking|GitHub Projects or a shared task board|

## 8\. Architecture and Data Flow

### High-level architecture

Browser/mobile web client → Next.js frontend → FastAPI backend → authentication/authorization → application services → legal retrieval, LLM provider, document processing and PostgreSQL/storage.

* Frontend: pages, accessible forms, chat, uploads, document preview and workspace.
* API gateway/application backend: validates identity, permissions, inputs, rate limits and request purpose.
* Legal assistant service: intent classification, question clarification, retrieval, grounded generation and citation assembly.
* Knowledge service: ingests official sources, stores metadata, chunks documents, creates embeddings and retrieves relevant passages.
* Document service: extracts text, performs OCR, creates summaries and generates drafts.
* Workspace service: stores matters, tasks, event records, notes and references.
* Directory service: serves verified legal-aid and official-service records.
* Audit and monitoring: records security-relevant events without unnecessarily logging sensitive content.

### RAG answer pipeline

1. Receive the user's question and selected language.
2. Detect the topic and identify missing jurisdiction or date details.
3. Ask a follow-up question if essential facts are missing.
4. Search the approved legal knowledge base using keyword and semantic retrieval.
5. Filter results by jurisdiction, source authority, effective date and document status.
6. Pass retrieved passages and metadata to the language model with strict grounding instructions.
7. Generate a plain-language answer with source-linked citations.
8. Validate that cited sources exist in the retrieved context; remove unsupported legal claims.
9. Return uncertainty, limitations and appropriate human/official referral prompts.
10. Store the conversation only according to user settings and retention policy.

### Document processing pipeline

11. Check file type, size and malware/security constraints.
12. Store the original in private storage with access controls.
13. Extract digital text or run OCR for scanned pages.
14. Preserve page numbers and extraction confidence.
15. Identify candidate entities, dates, clauses and events.
16. Show extracted facts to the user for confirmation.
17. Generate summary, timeline or draft only from confirmed or clearly labelled extracted data.
18. Keep source-to-output traceability.

## 9\. Legal Knowledge Base and Data Governance

The legal knowledge base should prioritize primary and official sources. Each record should include title, issuing authority, source URL, jurisdiction, document type, publication date, effective date where available, last checked date, version/status and ingestion timestamp.

### Candidate source categories

* India Code and official legislation repositories.
* Official Gazette notifications and amendment materials.
* Supreme Court of India and relevant High Court official judgments and orders.
* National Legal Services Authority and State/District Legal Services Authority portals.
* Official ministry, department and regulator guidance.
* Official consumer, cybercrime, RTI and public grievance portals.
* Official state government rules and procedures.

### Knowledge-base controls

* Do not rely on random blogs as authoritative legal sources.
* Track amendments, commencement dates, repeals and jurisdiction.
* Do not assume a central law applies identically to every state or situation.
* Keep historical versions where needed for events that occurred under earlier law.
* Review ingestion errors and broken source links.
* Add a human legal-review workflow for high-impact content.
* Display source freshness and warn when a source has not been recently checked.
* Respect website terms, copyright, access restrictions and applicable data-use rules.

## 10\. Database Design – Suggested Core Entities

|**Table**|**Key fields / purpose**|
|-|-|
|users|id, auth\_id, preferred\_language, accessibility\_preferences, created\_at|
|matters|id, user\_id, title, category, jurisdiction, status, issue\_summary, created\_at|
|conversations|id, matter\_id, user\_id, language, created\_at|
|messages|id, conversation\_id, role, content, source\_metadata, created\_at|
|documents|id, matter\_id, storage\_key, filename, mime\_type, checksum, status, uploaded\_at|
|document\_extractions|id, document\_id, page\_number, extracted\_text, confidence, extraction\_version|
|evidence\_items|id, matter\_id, document\_id, event\_date, description, verification\_status|
|timeline\_events|id, matter\_id, event\_date, title, description, source\_document\_id|
|generated\_drafts|id, matter\_id, template\_type, language, content\_version, review\_status|
|tasks|id, matter\_id, title, due\_date, due\_date\_source, status|
|reminders|id, task\_id, user\_id, notification\_channel, scheduled\_at|
|legal\_sources|id, title, authority, url, jurisdiction, effective\_date, last\_verified\_at, status|
|legal\_chunks|id, source\_id, text, page\_or\_section, embedding, version|
|directory\_entries|id, institution\_type, name, jurisdiction, address, phone, official\_url, verified\_at|
|consents|id, user\_id, purpose, scope, granted\_at, revoked\_at|
|audit\_events|id, user\_id, action, resource\_type, resource\_id, timestamp|

Use UUID identifiers, foreign keys, indexes, row-level security and explicit ownership checks. Store files outside public buckets. Avoid storing sensitive information in analytics, logs or URLs.

## 11\. API Design – Initial Endpoint Plan

|**Method**|**Endpoint**|**Purpose**|
|-|-|-|
|POST|/api/v1/chat|Send a legal-information question|
|GET|/api/v1/conversations|List user's conversations|
|POST|/api/v1/triage|Start guided problem intake|
|POST|/api/v1/triage/{id}/answers|Submit an intake answer|
|POST|/api/v1/documents/upload|Upload a document securely|
|POST|/api/v1/documents/{id}/analyze|Start document analysis|
|GET|/api/v1/documents/{id}|Get processing status and result|
|POST|/api/v1/drafts|Generate a document draft|
|GET|/api/v1/drafts/{id}|Retrieve a draft|
|POST|/api/v1/drafts/{id}/export|Export PDF or DOCX|
|GET|/api/v1/matters|List user's matters|
|POST|/api/v1/matters|Create a matter|
|POST|/api/v1/matters/{id}/evidence|Add evidence metadata|
|GET|/api/v1/matters/{id}/timeline|Get matter timeline|
|POST|/api/v1/tasks|Create an action task|
|GET|/api/v1/legal-aid|Search verified legal-aid directory|
|GET|/api/v1/sources/{id}|View legal-source metadata|
|DELETE|/api/v1/documents/{id}|Delete a user-owned document|

All endpoints must enforce authentication, ownership, input validation, rate limits and audit requirements. The endpoint list is a design proposal, not a claim that these APIs already exist.

## 12\. Security, Privacy and Responsible AI

* Use HTTPS in transit and encryption at rest through the selected hosting/storage provider.
* Use private storage buckets and short-lived signed download links.
* Apply database row-level security and server-side authorization checks.
* Never expose API keys or service-role credentials in frontend code.
* Use environment variables and separate development/test/production secrets.
* Apply upload size/type restrictions and malware scanning where available.
* Redact or minimize personal data before sending content to external AI services where feasible.
* Review provider retention, training-use, regional processing and contractual terms before using real user data.
* Obtain explicit consent for processing sensitive documents and sharing a case summary.
* Provide deletion/export controls and a clear retention policy.
* Use prompt-injection defenses: treat uploaded files and retrieved text as untrusted data, not instructions.
* Use output validation and citation checks for AI-generated legal content.
* Maintain an incident response and backup/restore plan.
* Conduct security testing before public launch.

### High-risk situations

The product should detect potential immediate danger, urgent criminal matters, child-safety concerns, domestic violence, arrest/detention concerns, imminent deadlines and other high-risk situations. It should provide carefully verified official emergency or specialist resources and encourage timely human assistance. The system must not attempt to investigate, adjudicate or replace emergency services.

## 13\. MVP Scope – What to Build First

For a hackathon, implement a narrow, reliable end-to-end experience rather than partially implementing every advanced feature.

### MVP must-have

* Responsive homepage and dashboard.
* English and Telugu user interface and chat flow, with Hindi as a stretch goal.
* AI legal assistant with a small, curated, source-linked knowledge base.
* Guided intake for one or two selected problem categories.
* RTI application and consumer grievance draft generation.
* PDF/DOCX export.
* Verified legal-aid directory for a limited pilot geography, with official links.
* One matter workspace with saved conversation, draft and checklist.
* Basic document upload and text extraction for supported PDFs.
* Clear disclaimers, privacy notice, consent and deletion controls.

### Stretch features

* Voice input and spoken answers.
* Evidence timeline from receipts and screenshots.
* Document clause explainer.
* Verified deadline extraction and reminders.
* Map-based legal-aid discovery.
* Human handoff summary.

### Defer until after the hackathon

* All 22 scheduled languages without quality validation.
* Automatic filing or submission to government portals.
* Automated legal outcome prediction.
* Full lawyer marketplace and payments.
* Complex court-case tracking integrations.
* Offline AI inference on low-end devices.
* Large-scale legal knowledge graph.

## 14\. Development Roadmap

|**Phase**|**Work**|**Deliverable**|
|-|-|-|
|0. Planning|Choose name, users, use cases, pilot geography, risk boundaries and success metrics|Approved product requirements|
|1. UX and frontend|Design system, responsive navigation, homepage, chat UI, dashboard and forms|Clickable frontend prototype|
|2. Backend foundation|FastAPI, database, auth, storage, API contracts and logging|Working authenticated backend|
|3. Legal knowledge|Curate official sources, ingestion, chunking, metadata, retrieval and citations|Grounded Q\&A prototype|
|4. Documents|Templates, guided fields, quality checks, PDF/DOCX export|Working document studio|
|5. Workspace|Matters, uploads, tasks, timeline and directory|Connected user workflow|
|6. Multilingual/accessibility|Telugu/English quality tests, voice, accessible forms and fallback|Usable language experience|
|7. Security/testing|Authorization, upload checks, prompt-injection tests, legal answer evaluation|Demo-ready release candidate|
|8. Deployment/demo|Deploy, seed safe demo data, prepare scripted user journey and pitch|Hackathon presentation|

### Suggested short hackathon schedule

* Day 1: Scope, UI skeleton, database, authentication and API contract.
* Day 2: Chat interface, FastAPI integration and curated legal retrieval.
* Day 3: RTI/consumer draft generation and export.
* Day 4: Matter workspace, directory and document upload.
* Day 5: Telugu testing, security checks, deployment and demo rehearsal.

This is an illustrative five-day plan. Adjust based on team size, API access, event rules and actual time available.

## 15\. Team Roles and Work Split

|**Role**|**Responsibilities**|
|-|-|
|Frontend developer|Next.js pages, design system, chat, forms, accessibility and API integration|
|Backend developer|FastAPI, auth, database, storage, APIs and permissions|
|AI/RAG developer|Knowledge ingestion, embeddings, retrieval, prompts, citations and evaluation|
|Document/data developer|OCR, PDF/DOCX generation, templates, extraction and timeline|
|Product/research lead|User flows, official-source verification, legal review coordination, testing and pitch|

For a smaller team, combine roles. One person should own source verification and safety review even if they also handle another technical area.

## 16\. Testing and Evaluation Plan

### Functional testing

* Test sign-up, sign-in, sign-out and access restrictions.
* Test chat, follow-up questions, source links and conversation saving.
* Test document upload, OCR, analysis, export and deletion.
* Test matter ownership and unauthorized access attempts.
* Test mobile, desktop and low-bandwidth behavior.

### Legal and AI quality testing

* Create a reviewed test set of common questions in English and Telugu.
* Check whether every legal claim is supported by a retrieved source.
* Test outdated law, conflicting sources and missing jurisdiction.
* Test questions with insufficient facts and ensure the system asks follow-ups.
* Test hallucinated section numbers and fabricated case citations.
* Test translation of legal terms with a human-reviewed glossary.
* Test urgent/high-risk prompts and referral behavior.
* Measure retrieval relevance, citation correctness, answer faithfulness and language quality.

### Suggested project metrics

* Percentage of answers with valid source citations.
* Percentage of tested legal claims supported by the cited material.
* Accuracy of extracted names, dates and amounts on a reviewed sample.
* Successful completion rate for the guided user journey.
* Document draft completeness score.
* Telugu user comprehension and translation quality from human review.
* Time taken to complete a sample RTI or grievance draft.
* Accessibility test pass rate and mobile usability.

## 17\. Hackathon Demonstration Script

A focused five-minute demonstration should show one complete user journey rather than a long tour of every menu.

1. Open the homepage and introduce the problem: people struggle to understand legal processes and language-heavy information.
2. Switch to Telugu and describe a sample online-shopping non-delivery issue using text or voice.
3. Show the AI asking clarifying questions rather than jumping to a legal conclusion.
4. Show a source-grounded explanation with official links and uncertainty notes.
5. Generate a consumer grievance draft using fictional demo details.
6. Upload a sample receipt and order confirmation; show extracted dates and a draft timeline.
7. Save the matter to the workspace and show the action checklist.
8. Open the legal-aid directory and show verified official assistance links.
9. Close with privacy, source transparency and human-escalation safeguards.

|**Use fictional names, phone numbers, addresses, receipts and case details in the demo. Do not use real people's legal documents or personal data.**|
|-|

## 18\. Risks and Mitigations

|**Risk**|**Mitigation**|
|-|-|
|Hallucinated law or sections|RAG grounding, source validation, test sets and refusal when unsupported|
|Outdated legislation|Effective-date metadata, amendment monitoring and legal review|
|Poor regional-language translation|Human-reviewed glossary, side-by-side original and translation, uncertainty flag|
|Sensitive document exposure|Private storage, minimization, consent, access controls and retention limits|
|Prompt injection in uploaded files|Treat documents as untrusted content; isolate instructions and validate outputs|
|Incorrect deadlines|Only calculate from verified rules; show calculation and require confirmation|
|Unverified directory contacts|Official-source verification and last-verified timestamp|
|Free-tier limits or service outages|Provider abstraction, quotas, caching of public content and graceful fallback|
|Scope creep|Lock MVP scope and defer advanced integrations|
|Misleading product claims|Describe as legal information assistance; do not promise outcomes or legal representation|

## 19\. Cost and Free-Tier Strategy

A prototype can be developed with a target cash budget of ₹0 by using local development, open-source libraries and services' free tiers where available. Zero cost is not guaranteed: quotas, payment requirements, regional availability and provider terms can change.

* Frontend: Next.js, TypeScript, Tailwind CSS and open-source UI components.
* Backend: Python and FastAPI.
* Database/auth/storage: Supabase free tier for a prototype, subject to current limits.
* Vector search: FAISS locally or pgvector if supported by the selected database plan.
* AI: a provider's free tier for synthetic demo data, or a locally run open model if hardware permits.
* OCR/PDF/DOCX: Tesseract, PyMuPDF, ReportLab and python-docx.
* Maps: OpenStreetMap with Leaflet instead of a paid map API for the prototype.
* Version control: GitHub.
* Hosting: free-tier frontend/backend hosting only after checking current sleep, bandwidth, build and usage limits.

|**Never promise unlimited free AI, translation, speech or hosting. Verify current quotas and data-use terms before deployment. Use fictional demo data on free AI tiers unless their privacy and processing terms have been reviewed.**|
|-|

## 20\. Acceptance Criteria for the First Release

* A user can sign in and create a legal matter.
* A user can describe a selected issue in English or Telugu.
* The assistant asks clarifying questions when required.
* The assistant returns a plain-language response with working official-source links.
* The system does not invent a legal citation when a source cannot be found.
* A user can create and download at least one RTI draft and one consumer grievance draft.
* A user can upload a supported PDF and see extracted text with page references.
* A user can save a draft and action checklist in their matter workspace.
* A user can find at least a small pilot set of verified legal-aid institutions and official services.
* A user can delete their uploaded demo document and understand what deletion covers.
* Unauthorized users cannot access another user's matter or files.
* The application displays clear legal-information, privacy and AI limitation notices.

## 21\. Open Decisions Before Development

* Confirm final product name and branding; 'NyayaMitra AI' is a working name.
* Confirm hackathon duration, team size and judging criteria.
* Choose pilot languages: recommended English + Telugu first.
* Choose pilot problem categories: recommended consumer grievance + RTI first.
* Choose a limited pilot geography for directory verification.
* Select an AI provider only after reviewing current API access, cost, quota and data-use terms.
* Decide whether user accounts are required for the first demo or whether a safe guest demo is sufficient.
* Identify a qualified legal reviewer or mentor for templates and knowledge-base review.
* Confirm whether the event permits external APIs and cloud deployment.

## 22\. Reference Portals to Verify During Implementation

* **National Legal Services Authority (NALSA):** https://nalsa.gov.in/
* **India Code:** https://www.indiacode.nic.in/
* **Tele-Law:** https://tele-law.in/
* **National Cyber Crime Reporting Portal:** https://cybercrime.gov.in/
* **National Consumer Helpline:** https://consumerhelpline.gov.in/
* **RTI Online (Central Government):** https://rtionline.gov.in/
* **OpenStreetMap:** https://www.openstreetmap.org/
* **Supabase documentation:** https://supabase.com/docs
* **FastAPI documentation:** https://fastapi.tiangolo.com/
* **Next.js documentation:** https://nextjs.org/docs

These are starting points, not an exhaustive list. Verify each portal's current scope, eligibility, jurisdiction and official status before presenting it as the correct route for a user's situation.

## 23\. Final Product Definition

|**NyayaMitra AI is a multilingual, source-grounded legal information and action-navigation platform that helps people understand common legal problems, organize their information, prepare draft documents and connect with verified official or human assistance.**|
|-|

Build the first release around five pillars: Understand, Prepare, Organize, Navigate and Connect. Prioritize correctness, transparency, privacy and accessibility over the number of AI features. A smaller, reliable end-to-end experience is stronger than a large collection of incomplete modules.

\---

# PART B — NyayaMitra AI Website UI/UX Specification

*Your Rights. Your Language. Your Justice.*

Version 1.0 | 24 November 2026 | Companion to the NyayaMitra AI Complete Project Blueprint (Part A)

## 1\. Purpose and Scope

This part defines how the NyayaMitra AI website should look, feel and behave. It translates the product blueprint into pages, components, user flows, visual design rules and accessibility requirements that the frontend team can build in Next.js, Tailwind CSS and shadcn/ui.

The UI must serve one core promise: **Understand your issue → know your options → organize your information → prepare a draft → connect to appropriate help.**

Scope is split into two levels, following the blueprint's MVP guidance:

* **MVP (build first):** homepage, auth, dashboard, chat assistant, guided intake, document studio (RTI and consumer grievance), basic upload, one matter workspace, legal-aid directory (pilot geography), English and Telugu interface, disclaimers and consent screens.
* **Stretch / later:** voice-first journey, evidence timeline, clause explainer, deadline reminders, map view, human handoff summary, Hindi and other languages.

## 2\. Users and Design Implications

|User|What they need from the UI|
|-|-|
|First-time citizen with low legal literacy|Plain words, one clear action per screen, no jargon, large tap targets|
|Telugu/Hindi speaker|Language switch visible on every page, native-script typography, voice option|
|Mobile-first user on a slow network|Light pages, low-bandwidth mode, progressive loading, no heavy animation|
|User with a legal notice or agreement|Easy upload, clear progress, traceable summaries|
|Volunteer or student|Learning centre that is separate from personal legal guidance|

Most users will arrive on a phone. **Design mobile-first (360 px width), then scale up to tablet and desktop.**

## 3\. UX Principles

1. **Trust before features.** Show sources, last-verified dates and clear "information, not legal advice" labels in the interface itself, not only in the footer.
2. **One question at a time.** Intake and drafting use step-by-step flows, never long forms.
3. **Language first.** The user chooses a language on first visit; it persists and can be changed anywhere.
4. **Show uncertainty honestly.** AI answers carry visible confidence and verification states instead of hiding doubt.
5. **User stays in control.** Nothing is saved, shared or submitted without an explicit action and consent.
6. **Calm, serious, humane.** Legal problems are stressful. The interface should feel reassuring, not playful or alarming.
7. **Safety always reachable.** An emergency and legal-aid help link is visible on every page.

## 4\. Visual Design System

### 4.1 Colour palette

The palette should feel trustworthy and civic. Avoid red as a decorative colour; reserve it for urgent warnings.

|Token|Purpose|Suggested value|
|-|-|-|
|Primary|Buttons, links, active states|Deep indigo `#1E3A8A`|
|Primary hover|Hover and pressed state|`#1E40AF`|
|Accent|Highlights, progress, "verified" marks|Teal `#0F766E`|
|Background|Page background|Warm off-white `#FAFAF7`|
|Surface|Cards, panels|White `#FFFFFF`|
|Text|Body text|Near-black `#111827`|
|Muted text|Secondary text|`#4B5563`|
|Border|Dividers and outlines|`#E5E7EB`|
|Success|Completed, verified source|`#15803D`|
|Warning|Needs verification, check details|Amber `#B45309`|
|Danger|Urgent or high-risk alert|`#B91C1C`|

All text and interface colours must meet WCAG 2.2 AA contrast (4.5:1 for body text, 3:1 for large text and UI components). A dark theme and a high-contrast theme should use the same tokens, defined as CSS variables.

### 4.2 Typography

|Use|Font suggestion|Notes|
|-|-|-|
|English UI and body|Inter or Source Sans 3|Clean and readable at small sizes|
|Telugu|Noto Sans Telugu|Slightly larger line height (1.7) than English|
|Hindi|Noto Sans Devanagari|Same treatment as Telugu|
|Headings|Same family, semibold|Avoid decorative fonts for legal content|

Base body size is **16 px minimum** (18 px in accessibility mode). Line length stays between 60 and 75 characters. Always test every screen with Telugu text, since it is often longer and taller than English.

### 4.3 Spacing, shape and elevation

* 4 px spacing grid (4, 8, 12, 16, 24, 32, 48).
* Rounded corners: 8 px for inputs and buttons, 12 px for cards.
* Minimal shadows; prefer borders. Use one soft shadow level for floating elements such as modals.
* Minimum touch target: 44 × 44 px.

### 4.4 Iconography and imagery

* Use one consistent icon set (Lucide, which pairs well with shadcn/ui).
* A scales-of-justice mark may be used in the logo; avoid stock photos of courtrooms or gavels, which feel intimidating.
* Illustrations, where used, should be simple and culturally neutral.

### 4.5 Motion

Use Framer Motion sparingly: short fades and slides (150–250 ms) for step changes and panels. Respect `prefers-reduced-motion` by disabling non-essential animation. No auto-playing or looping animation.

## 5\. Site Map and Navigation

### 5.1 Page inventory

|Page|Route|Access|Phase|
|-|-|-|-|
|Home / landing|`/`|Public|MVP|
|Sign in / Sign up|`/auth`|Public|MVP|
|Dashboard|`/dashboard`|Signed in|MVP|
|Legal assistant (chat)|`/assistant`|Signed in or guest with limits|MVP|
|Guided intake|`/intake`|Signed in|MVP|
|Matters list|`/matters`|Signed in|MVP|
|Matter workspace|`/matters/\[id]`|Signed in|MVP|
|Document studio|`/drafts` and `/drafts/\[id]`|Signed in|MVP|
|Document scanner|`/documents`|Signed in|MVP (basic)|
|Legal aid directory|`/legal-aid`|Public|MVP|
|Learning centre|`/learn`|Public|Stretch|
|Settings and privacy|`/settings`|Signed in|MVP|
|About, sources and disclaimer|`/about`, `/sources`, `/disclaimer`|Public|MVP|

### 5.2 Primary navigation

* **Desktop:** top bar with logo, Assistant, My Matters, Documents, Find Legal Aid, Learn, language switcher, accessibility toggle and profile menu.
* **Mobile:** compact top bar (logo, language, menu) plus a **bottom tab bar** with Home, Assistant, Matters, Legal Aid, More.
* **Persistent help button:** "Need urgent help?" opens a panel with emergency contacts and a legal-aid link.
* **Breadcrumbs** inside matters and drafts so users always know where they are.

## 6\. Page-by-Page Specification

### 6.1 Home / landing page

**Goal:** explain the product in five seconds and get the user into a language and a first action.

**Sections, in order:**

1. **Hero:** headline ("Understand your rights in your own language"), one-line subtext, language selector, and two buttons: *Tell your story* (primary) and *Find legal aid* (secondary). A microphone button is shown once voice is available.
2. **How it works:** four steps shown as cards: Describe → Understand → Prepare → Get help.
3. **What you can do:** feature cards for the assistant, draft documents, document explainer, legal-aid finder and learning centre.
4. **Trust strip:** "Answers linked to official sources", "Your data stays private", "Not a law firm".
5. **Example journeys:** two or three short scenarios, such as a delayed order or an RTI request.
6. **Footer:** disclaimer, privacy, sources, language links and an emergency help link.

### 6.2 Sign in / Sign up

* Single clean card, email or phone sign-in via Supabase Auth.
* Short privacy note with a link, not a wall of text.
* Optional **guest mode** with limits (no saving) for first-time exploration.
* Clear error messages in the selected language.

### 6.3 Dashboard

**Goal:** show the user where they left off and what to do next.

* Greeting and language indicator.
* **Start something new** card row: Ask a question, Start guided intake, Prepare a draft, Upload a document.
* **My matters** list with title, category, status chip and last activity.
* **Next steps** panel: open checklist items across matters.
* **Reminders** panel (stretch) showing only user-created or verified dates.
* A small "Saved information and privacy" shortcut.

### 6.4 Legal assistant (chat)

This is the most important screen. See Section 7 for the detailed component design.

**Layout:**

* **Desktop:** three zones: left sidebar (conversations and matter selector), centre chat, right panel (sources and details for the selected answer).
* **Mobile:** full-screen chat; sources open in a bottom sheet.

**Key elements:** message list, input bar with text, microphone and attach buttons, language and mode toggles (Plain language / Step by step), suggested follow-up chips, and a persistent small disclaimer line under the input.

### 6.5 Guided intake ("Tell your story")

**Flow:**

1. Describe the problem in text or voice, in any language.
2. Confirm or change the suggested category (consumer, employment, tenancy, and so on).
3. Answer adaptive follow-up questions, **one per screen**, with a visible progress indicator.
4. Provide jurisdiction (state and district) and key dates where needed.
5. Review the **structured summary**, split into *What you told us*, *What we assumed* and *What is missing*.
6. Receive possible pathways and an editable action checklist, then save it as a matter.

Urgency screening runs throughout. If a high-risk answer appears, an alert banner interrupts the flow with verified emergency or specialist resources.

### 6.6 Matter workspace

A tabbed workspace for one issue.

|Tab|Contents|
|-|-|
|Overview|Issue summary, status, jurisdiction, next step|
|Chat|Saved conversations for this matter|
|Action plan|Checklist with statuses: not started, in progress, completed; notes and reference numbers|
|Documents|Uploaded files and generated drafts|
|Evidence and timeline|Evidence list and chronological timeline (stretch)|
|Dates|Reminders and extracted dates with verification labels|
|Export / Share|Case summary export, revocable sharing controls (later)|

On mobile the tabs become a horizontally scrollable tab strip.

### 6.7 Document studio

**Template picker** shows cards for RTI application, consumer grievance and (later) government representation, workplace complaint and legal-aid application.

**Drafting flow:**

1. Pick a template and see a plain-language description and what the user will need.
2. Fill in guided fields, with a "use information from my matter" option, each reuse needing approval.
3. Preview the generated draft side by side with the form (desktop) or in tabs (mobile).
4. Run the **completeness check**: missing names, dates, addresses, attachments.
5. Review warnings (signature required, fees, prescribed forms).
6. Export to PDF or DOCX.

Every draft shows a **"Draft – review before use"** badge and a revision history.

### 6.8 Document scanner and explainer

* Drag-and-drop or camera upload with file type and size rules shown in advance.
* Consent checkbox before processing.
* Processing state with progress steps: uploaded, text extracted, analysed.
* Result view with two panes: original document (with highlights) and plain-language summary. Each extracted point links back to a page and text snippet.
* Warnings for poor scan quality or missing pages.
* A "Questions to ask a lawyer" list at the bottom.

### 6.9 Legal aid directory

* Filters for state, district and locality, plus a search box.
* **List view** (MVP) with institution name, type (SLSA, DLSA, taluk committee), address, phone, hours and official link.
* Each entry shows a **"Last verified"** date and source.
* **Map view** (stretch) using Leaflet and OpenStreetMap; list and map stay in sync.
* Eligibility text is labelled as guidance with a prompt to confirm with the authority.
* Call and "copy address" buttons for mobile users.

### 6.10 Learning centre (stretch)

* Topic grid: constitutional rights, consumer rights, cyber safety, labour, tenancy, women's rights.
* Guide pages with source links, a last-reviewed date and an audio option.
* "What should I do if…?" scenario cards, glossary and short quizzes.
* Visibly separate from personal matters, with a note that guides are general information.

### 6.11 Settings and privacy

* Language and accessibility preferences (text size, contrast, reduced motion).
* Saved data controls: view, export, delete matters and documents.
* Consent log with the ability to revoke.
* Conversation saving on or off.

## 7\. Core Component Library

Build these once, reuse everywhere, on top of shadcn/ui and Radix UI.

|Component|Behaviour|
|-|-|
|**Language switcher**|Dropdown with native names (English, తెలుగు, हिन्दी); persists across sessions|
|**Chat message bubble**|User and assistant variants; assistant messages include source chips, a confidence label and actions (copy, listen, translate)|
|**Source chip and source drawer**|Shows title, issuing authority, provision, date and official link; opens full details in a side panel or bottom sheet|
|**Verification badge**|States: *Verified source*, *Needs verification*, *User-provided, unverified*|
|**Disclaimer banner**|Short, persistent, dismissible per session but always reachable|
|**Emergency help panel**|Always-available slide-over with verified emergency and legal-aid links|
|**Stepper / progress bar**|Used in intake and drafting; announces progress to screen readers|
|**Question card**|One question, large input or choice buttons, back and skip actions|
|**Matter card**|Title, category chip, status, last activity|
|**Checklist item**|Checkbox, status select, notes field, reference-number field|
|**Timeline item**|Date, title, description, link back to source file and page|
|**File upload zone**|Drag and drop, camera, progress, error and retry states|
|**Draft editor**|Form on one side, live preview on the other; completeness indicator|
|**Directory card**|Institution details, last-verified date, call, copy and directions actions|
|**Consent dialog**|Plain-language purpose, what is processed, with explicit accept and decline|
|**Toast and inline alerts**|Success, warning and error, always with text plus an icon|

## 8\. Key User Flows

### Flow A: Telugu user, consumer complaint

Home → pick Telugu → *Tell your story* (voice or text) → confirm "Consumer" category → follow-up questions → summary → source-linked explanation → open Document studio → consumer grievance draft → completeness check → export PDF → add to action plan.

### Flow B: Upload and understand an agreement

Dashboard → Upload a document → consent → processing → summary and clause list → highlighted clauses → "Questions to ask a lawyer" → save to a new matter.

### Flow C: RTI application

Assistant or Document studio → RTI template → guided questionnaire → preview → completeness check → export → mark "filed" manually with the acknowledgement number.

### Flow D: High-risk situation

Any screen → high-risk keywords or answers detected → **interrupting banner** with verified emergency and specialist resources → option to continue with the regular flow afterwards.

## 9\. Content and Tone Guidelines

* Short sentences, everyday words. Explain legal terms in brackets or with a tooltip the first time they appear.
* Never use "you will win", "you are eligible" or "this is legal/illegal" as flat statements. Use phrases such as "this may apply" and "please confirm with".
* Label every legal answer with its sources and, where relevant, the date they were last checked.
* Error messages say what happened and what to do next, with no blame.
* Keep translations reviewed against a legal-terminology glossary; show original English terms alongside Telugu or Hindi for key legal words.
* Provide microcopy keys in a translation file from day one (for example with `next-intl`), never hard-coded text in components.

## 10\. Accessibility Requirements

* Target **WCAG 2.2 AA**.
* Full keyboard navigation with visible focus rings, logical tab order and skip-to-content links.
* Semantic HTML and ARIA only where needed; Radix primitives handle dialogs, menus and tabs.
* Screen-reader labels for icon buttons, status chips and the chat live region (new messages announced politely).
* **Accessibility mode:** one-click toggle for larger text, high contrast and reduced motion, remembered per user.
* Do not rely on colour alone; combine colour with text and icons.
* Form fields have visible labels, helper text and clear error messages linked with `aria-describedby`.
* Captions or transcripts for any audio, and a text alternative for every spoken answer.
* Test with a screen reader (NVDA or TalkBack) and keyboard only before the demo.

## 11\. Responsive Behaviour

|Breakpoint|Layout approach|
|-|-|
|Mobile (below 640 px)|Single column, bottom tab bar, bottom sheets for sources and filters, sticky input bar in chat|
|Tablet (640–1024 px)|Two columns where useful, collapsible sidebar|
|Desktop (above 1024 px)|Three-zone assistant layout, side-by-side draft editor and preview|

Low-bandwidth mode: skip non-essential images and animation, lazy-load maps and heavy components, cache public guides, and show text-first layouts.

## 12\. Required States for Every Screen

Every screen and component needs designed versions of:

* **Loading:** skeleton placeholders, not blank space; reassure the user during long AI or OCR tasks.
* **Empty:** helpful first-use guidance with one clear action.
* **Error:** plain explanation and a retry or alternative path.
* **Offline or slow network:** notice and saved-draft protection.
* **Unverified or low-confidence content:** visible warning label.
* **Success:** calm confirmation with the next suggested step.

## 13\. Trust, Safety and Privacy in the Interface

* A short disclaimer sits beneath the chat input and on every draft and summary.
* Consent dialogs appear before the first upload, before sending content to an AI service, and before any sharing.
* Sensitive data never appears in URLs or page titles.
* Users can see which files and chats exist, and delete them from Settings.
* Extracted facts and dates are shown as **"extracted, please confirm"** until the user verifies them.
* Calculated legal deadlines display the rule, source and calculation steps, or are labelled "needs human verification".
* The interface never submits anything to an authority on the user's behalf in the MVP.

## 14\. Frontend Technical Notes

|Concern|Approach|
|-|-|
|Framework|Next.js (App Router) with TypeScript|
|Styling|Tailwind CSS with design tokens as CSS variables|
|Components|shadcn/ui on Radix UI|
|Forms|React Hook Form with Zod validation|
|Data|TanStack Query against the FastAPI endpoints|
|i18n|`next-intl` or similar, with English and Telugu from the start|
|Animation|Framer Motion with reduced-motion support|
|Maps|Leaflet with OpenStreetMap, loaded lazily|
|Testing|Vitest for components, Playwright for flows, axe for accessibility checks|

Suggested folder structure: `app/` for routes, `components/ui` for shadcn primitives, `components/features` for chat, intake, drafts and directory, `lib/` for API client and utilities, `messages/` for translation files and `styles/tokens.css` for design tokens.

## 15\. UI Delivery Plan

|Step|Work|Output|
|-|-|-|
|1|Finalize design tokens, fonts and component list in Figma|Design system|
|2|Wireframe the five MVP flows on mobile first|Low-fidelity wireframes|
|3|High-fidelity screens: Home, Dashboard, Chat, Intake, Draft studio, Directory|Clickable Figma prototype|
|4|Build the component library and layout shell in Next.js|Reusable components|
|5|Implement pages against mock data, then connect the APIs|Working frontend|
|6|Telugu and accessibility pass, then low-bandwidth pass|Tested UI|
|7|Polish for the demo, with a rehearsed user journey|Demo-ready UI|

## 16\. UI Acceptance Checklist

* Every MVP page works at 360 px width and on desktop.
* English and Telugu are both usable on every MVP screen, with no clipped text.
* A first-time user can start the assistant or intake within two taps from the home page.
* Every AI answer shows sources, a verification label and a disclaimer.
* Every draft shows a review warning and passes the completeness check before export.
* Emergency help is reachable from every page.
* Keyboard-only and screen-reader checks pass on chat, intake and drafting.
* Loading, empty and error states exist for all screens.
* Consent and deletion controls work and are easy to find.
* No screen implies guaranteed legal outcomes or replaces professional advice.

## 17\. Open UI Decisions

* Final product name, logo and brand colours (confirm name and domain availability first).
* Which languages ship in the MVP interface (English and Telugu confirmed; Hindi as stretch).
* Whether guest mode allows chat before sign-in, and with what limits.
* Pilot geography for the legal-aid directory.
* Whether to include a dark theme in the hackathon build or only light and high-contrast.
* Whether the home page should lead with voice input or text input.

\---

# PART C — BUILD ORDER, ENVIRONMENT AND DEFINITION OF DONE

## C.1 Build phases (follows Part A §14 roadmap; finish each before the next)

|Phase|Build|Verify before moving on|
|-|-|-|
|0. Setup|Create repo layout (Part 0 §0.7), `CLAUDE.md`, `PROGRESS.md`, `.env.example`, lint/type-check/test tooling for both apps|Both apps start with one command each; empty test suites pass|
|1. UX and frontend shell|Design tokens, fonts (Inter, Noto Sans Telugu), shadcn/ui setup, layout shell, desktop and mobile navigation, language switcher, emergency help panel, disclaimer banner, Home, Dashboard, Chat UI, intake and draft forms against **mock data**|All MVP pages render at 360 px and desktop in English and Telugu; axe shows no critical issues|
|2. Backend foundation|FastAPI app, config, auth middleware, Supabase migrations for Part A §10 tables, row-level security, storage adapter, audit events, rate limits, API contracts for Part A §11|Auth and ownership tests pass; an unauthorized user cannot read another user's matter or file|
|3. Legal knowledge|Source ingestion (metadata fields from Part A §9), chunking, embeddings adapter, keyword + semantic retrieval, filters (jurisdiction, authority, effective date, status), RAG pipeline from Part A §8, citation validator|Answers carry valid citations; unsupported claims are removed; "cannot verify" path works; missing-jurisdiction triggers a follow-up|
|4. Documents|RTI and consumer grievance templates (versioned, with jurisdiction metadata), completeness checks, PDF (ReportLab) and DOCX (python-docx) export, PDF upload with PyMuPDF text extraction and page references, document pipeline from Part A §8|A user can create and download one RTI draft and one consumer grievance draft; extracted text shows page references|
|5. Workspace|Matters, saved conversations, drafts, action checklist, tasks, notes, reference numbers, legal-aid directory (list view, filters, last-verified dates)|One connected flow: intake → matter → chat → draft → checklist → directory|
|6. Multilingual and accessibility|English and Telugu translation files, glossary of legal terms, voice input/output through adapters (stretch), keyboard and screen-reader pass, accessibility mode, low-bandwidth mode|Telugu has no clipped or missing text; keyboard-only run of chat, intake and drafting passes|
|7. Security and testing|Upload type/size checks, prompt-injection tests, authorization tests, legal-answer evaluation set (Part A §16), consent and deletion flows|Part A §20 acceptance criteria and Part B §16 checklist both pass|
|8. Deploy and demo|Seed fictional demo data, rehearse the demo script (Part A §17), deployment configuration for the chosen hosts|Scripted five-minute journey runs cleanly in demo mode and with real keys|

**Stretch items** (voice, evidence timeline, clause explainer, deadline reminders, map view, human handoff summary) only start after Phase 7 passes.
**Deferred items** (Part A §13 "Defer until after the hackathon") are not built.

## C.2 Environment template (`.env.example` — leave values empty; the user adds real keys later)

```bash
# ---------- General ----------
APP\_ENV=development
APP\_DEMO\_MODE=true                 # true = use mock adapters, no external keys needed
FRONTEND\_URL=http://localhost:3000
BACKEND\_URL=http://localhost:8000

# ---------- Supabase (auth, database, storage) ----------
NEXT\_PUBLIC\_SUPABASE\_URL=
NEXT\_PUBLIC\_SUPABASE\_ANON\_KEY=
SUPABASE\_URL=
SUPABASE\_SERVICE\_ROLE\_KEY=         # BACKEND ONLY. Never expose to the frontend.
DATABASE\_URL=

# ---------- AI providers (behind adapters) ----------
LLM\_PROVIDER=mock                  # mock | gemini | other
GEMINI\_API\_KEY=
EMBEDDINGS\_PROVIDER=mock           # mock | local | other
SPEECH\_PROVIDER=browser            # browser | other
TRANSLATION\_PROVIDER=llm           # llm | bhashini (if eligible)
BHASHINI\_USER\_ID=
BHASHINI\_API\_KEY=

# ---------- Storage and limits ----------
STORAGE\_BUCKET=user-documents      # private bucket, signed URLs only
MAX\_UPLOAD\_MB=10
ALLOWED\_UPLOAD\_TYPES=pdf,png,jpg,jpeg,txt
RATE\_LIMIT\_PER\_MINUTE=30

# ---------- Feature flags ----------
FEATURE\_GUEST\_MODE=true
FEATURE\_VOICE=false
FEATURE\_MAP\_VIEW=false
FEATURE\_EVIDENCE\_TIMELINE=false
FEATURE\_REMINDERS=false
```

Rules: `.env` and `.env.local` are git-ignored; only `.env.example` is committed; the frontend reads only `NEXT\_PUBLIC\_\*` variables; the code must start and run the full MVP journey with `APP\_DEMO\_MODE=true` and all keys blank.

## C.3 Commands Claude Code should set up and keep working

```bash
# frontend
cd frontend \&\& npm install \&\& npm run dev        # http://localhost:3000
npm run lint \&\& npm run typecheck \&\& npm run test \&\& npm run test:e2e

# backend
cd backend \&\& python -m venv .venv \&\& source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload                    # http://localhost:8000/docs
pytest
```

## C.4 Definition of done for the first release

The release is done only when **all** of these hold:

1. Every item in **Part A §20** (Acceptance Criteria for the First Release) passes.
2. Every item in **Part B §16** (UI Acceptance Checklist) passes.
3. The **Part A §17** demo journey runs end to end using fictional data.
4. The non-negotiable rules in **Part 0 §0.5** are covered by automated tests where possible.
5. `PROGRESS.md` lists what is real, what is mocked, and what needs real API keys.

## C.5 First message to give Claude Code

> Read `SPEC.md` completely, starting with Part 0. Create the repository layout from §0.7 and complete \*\*Phase 0\*\* and \*\*Phase 1\*\* from Part C, using mock data and mock adapters (no API keys yet). Update `PROGRESS.md`, run the lint, type-check and test commands, and tell me what works and what you assumed before starting Phase 2.

