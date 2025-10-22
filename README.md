# Reddit Graph Analytics Platform (a.k.a. My Descent into Data-Driven Madness) 

An overly ambitious attempt at fashioning a so-called "big data analytics platform" that guzzles Reddit's firehose in real-time, transmutes it into a tangled graph in Neo4j, and then proceeds to philosophically ponder (via algorithms) who yells loudest on the Internet.

Or, more soberly: a graph-based data pipeline that ingests Reddit content, models it as a proper network, performs various graph-theoretic incantations (PageRank, community detection, sentiment diffusion, the works), and then spits out plots and interactive visualizations that almost make it seem like I knew what I was doing.

## 🎯 What This Thing Actually Does

At its core, the project is a Frankenstein's monster of data engineering, text processing, and graph analysis — stitched together with an unhealthy amount of caffeine and questionable design decisions.

It:

- Streams live Reddit data (posts, comments, users) through PRAW, occasionally screaming at API rate limits.
- Models everything as a graph in Neo4j, because relational databases are for people who don't believe in chaos.
- Runs graph algorithms like PageRank and community detection to quantify Reddit's existential angst.
- Visualizes everything with pyvis and matplotlib, because a colorful network graph forgives many sins.
- Pretends to be production-ready, complete with modular code, configuration files, and a README that lies only a little.

## Architecture (or, The Overcomplicated Data Journey)

```
Reddit API (PRAW)
       ↓
Streaming & Collection (mild chaos)
       ↓
Cleaning & Preprocessing (major chaos)
       ↓
Sentiment Analysis (VADER, bless its soul)
       ↓
Neo4j Graph Database (organized chaos)
       ↓
Cypher Queries & Graph Algorithms
       ↓
Visualizations & Reports (illusion of order)
```

## Noteworthy Shenanigans

### Real-Time Data Collection
Streams Reddit posts and comments like a man possessed, gracefully handling deleted content and Reddit's arbitrary whims (read: 429s).

### Sentiment & Feature Engineering
Text gets funneled through VADER, engagement metrics are computed, and users are sorted into categories like lurkers, power users, and suspected bots. (The bots always win.)

### Graph Schema (My Magnum Opus of Overthinking)

**Nodes:**
- **User**: karma, age, sentiment, etc.
- **Post**: title, score, vibes.
- **Comment**: text, depth, sentiment, pain.
- **Subreddit**: where it all goes down.

**Relationships:**
- `(User)-[:POSTED]->(Post)`
- `(Comment)-[:REPLIES_TO]->(Comment|Post)`
- `(Post)-[:IN_SUBREDDIT]->(Subreddit)`
- `(User)-[:ACTIVE_IN]->(Subreddit)`
- and a few others that made sense at 3 a.m.

##  Analytics & Queries

From the mundane (top 10 users) to the masochistic (sentiment propagation networks), the Cypher queries range from "oh, that's neat" to "why would anyone ever need this?"

Highlights include:
- **PageRank** for user influence (Reddit aristocracy)
- **Community detection** (echo chambers confirmed)
- **Sentiment flow** (sadness spreads faster)
- **Cross-subreddit bridges** (the brave few who post in both r/programming and r/relationship_advice)

##  Visualization

Because no data project is complete without pretty pictures:
- Interactive network graphs for maximum click-and-drag satisfaction
- Sentiment heatmaps to prove that anger is the Internet's true universal language
- Viral cascade plots for posts that went places
- Community structures that look suspiciously like spiderwebs spun by caffeine molecules

##  Technical Notes (a.k.a. What I Broke and Then Fixed)

- Python 3.8+ with more dependencies than a modern web app
- Neo4j (which, shockingly, behaved itself)
- PRAW for Reddit access — a delightful API until it isn't
- Threading used sparingly (I learned my lesson from alebi)
- Logging, error handling, and configuration: present and mostly functional

##  Future Me Will Probably Regret Promising These

- Kafka-based streaming, because why not overcomplicate it
- Plotly Dash dashboard for real-time graphs nobody asked for
- ML models that pretend to predict virality
- Docker, because I enjoy YAML suffering in new contexts

##  hmm

This project was a crash course in graph theory, data pipelines, and the unrelenting absurdity of real-world Reddit data. It's polished enough to show off, but messy enough to remind me that good engineering is 50% planning, 50% improvisation, and 10% praying Neo4j doesn't corrupt your graph mid-query.

Made with copious amounts of drugs, mild panic, and a slightly concerning affection for graph structures.
