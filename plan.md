# Startup Tracker MVP - Plan

## Overview

Build a startup activity tracker that monitors Instagram accounts of selected startups, collects new posts automatically, stores them in a database, generates AI summaries, and displays them through a simple dashboard.

The initial MVP will focus on only two startups:

* Senses India
* Go Zero

No LinkedIn, Twitter/X, or other sources will be included in the first version.

---

# Goal

Create a single place where users can quickly understand what startups are doing without manually checking Instagram.

Instead of reading dozens of posts, users receive:

* AI-generated summaries
* Categorized updates
* Chronological activity feed

---

# MVP Scope

## Included

### Instagram Monitoring

Track:

* New posts
* Captions
* Post URLs
* Post timestamps

### Data Storage

Store:

* Company name
* Source
* Caption
* Post URL
* Posted date
* Collection date

### AI Processing

Generate:

* Short summary
* Category

Example categories:

* Product Launch
* Marketing Campaign
* Collaboration
* Event
* Hiring
* General Update

### Dashboard

Display:

* Latest updates
* Company filter
* Summary
* Original Instagram link

---

## Excluded

For MVP we will NOT include:

* LinkedIn
* Twitter/X
* News websites
* Founder tracking
* Sentiment analysis
* Email digests
* User accounts
* Notifications
* RAG chat interface

These can be added in future iterations.

---

# Technical Architecture

## High Level Flow

Instagram Profile

↓

Playwright Collector

↓

PostgreSQL Database

↓

AI Summarization Service

↓

FastAPI Backend

↓

Frontend Dashboard

---

# Technology Stack

## Backend

* Python
* FastAPI

## Database

* PostgreSQL

## Scraping

* Playwright

## AI

* Gemini API

## Frontend

* Next.js

---

# Database Design

## posts

```sql
CREATE TABLE posts (
    id SERIAL PRIMARY KEY,
    company_name TEXT NOT NULL,
    source TEXT NOT NULL,
    post_url TEXT UNIQUE NOT NULL,
    caption TEXT,
    posted_at TIMESTAMP,
    collected_at TIMESTAMP DEFAULT NOW()
);
```

## summaries

```sql
CREATE TABLE summaries (
    id SERIAL PRIMARY KEY,
    post_id INTEGER REFERENCES posts(id),
    category TEXT,
    summary TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);
```

---

# Startup Configuration

Initial configuration file:

```yaml
companies:
  - name: Senses
    instagram: senses.india

  - name: Go Zero
    instagram: gozero_official
```

Adding new companies should only require updating this file.

---

# Collector Design

## Workflow

For each company:

1. Open Instagram profile
2. Extract latest posts
3. Check if post already exists
4. Save new posts
5. Queue post for AI processing

## Duplicate Prevention

Use:

```text
post_url
```

as the unique identifier.

If URL already exists:

* Skip processing

If URL is new:

* Insert into database
* Send for summarization

---

# AI Summarization

## Input

Instagram caption

## Prompt Goals

Generate:

* One concise summary
* One category

Example output:

```json
{
  "category": "Product Launch",
  "summary": "Go Zero announced a new dessert product line focused on low-calorie alternatives."
}
```

---

# API Endpoints

## Get Posts

```http
GET /posts
```

Returns latest updates.

## Filter by Company

```http
GET /posts?company=go-zero
```

## Get Single Post

```http
GET /posts/{id}
```

---

# Dashboard Requirements

## Feed View

Display:

* Company name
* Category
* Summary
* Post date
* Instagram link

## Filters

* All Companies
* Senses
* Go Zero

---

# Development Phases

## Phase 1

Project Setup

Deliverables:

* Repository setup
* FastAPI setup
* PostgreSQL setup
* Playwright setup

---

## Phase 2

Instagram Collection

Deliverables:

* Collect posts from Senses
* Collect posts from Go Zero
* Store posts in database

---

## Phase 3

AI Processing

Deliverables:

* Gemini integration
* Summary generation
* Category generation

---

## Phase 4

API Layer

Deliverables:

* Post retrieval endpoints
* Filtering endpoints

---

## Phase 5

Frontend Dashboard

Deliverables:

* Feed page
* Company filtering
* Post details page

---

# Success Criteria

The MVP is successful when:

1. New Instagram posts are automatically collected.
2. Duplicate posts are ignored.
3. Every new post receives an AI-generated summary.
4. Users can view startup activity through a dashboard.
5. New startups can be added through configuration without code changes.
6. A dynamic record of previous 5 posts is maintained

---
