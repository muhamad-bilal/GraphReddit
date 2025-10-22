# Reddit Graph Analytics Platform 🚀

An advanced big data analytics platform that streams Reddit data in real-time, models it as a sophisticated graph network in Neo4j, and performs cutting-edge graph analytics with stunning visualizations.

## 🎯 Project Overview

This project demonstrates professional-grade big data engineering and graph database expertise by:

- **Real-time Data Streaming**: Collecting live Reddit data using PRAW API
- **Advanced Graph Modeling**: Storing complex relationships in Neo4j
- **Sophisticated Analytics**: Implementing PageRank, community detection, sentiment propagation
- **Beautiful Visualizations**: Creating interactive network graphs and statistical plots
- **Production-Quality Code**: Modular, documented, and professional architecture

## 🏗️ Architecture

```
Reddit API (PRAW)
       ↓
Data Collection & Streaming
       ↓
Data Ingestion & Cleaning
       ↓
Sentiment Analysis & Feature Engineering
       ↓
Exploratory Data Analysis
       ↓
Neo4j Graph Database
       ↓
Simple & Complex Queries (Cypher + Graph Algorithms)
       ↓
Interactive Visualizations & Reports
```

## 🌟 Key Features

### 1. Real-Time Data Collection
- Streams posts, comments, and user data from multiple subreddits
- Captures metadata: scores, timestamps, awards, engagement metrics
- Handles deleted content and API rate limits gracefully

### 2. Comprehensive Preprocessing
- **Sentiment Analysis**: VADER sentiment scoring on all text
- **Engagement Metrics**: Calculates engagement rates and virality indicators
- **User Classification**: Categorizes users (lurkers, commenters, power users, bots)
- **Topic Extraction**: Identifies key themes in discussions

### 3. Rich Graph Schema

**Nodes:**
- **User**: karma, account age, activity metrics, sentiment
- **Post**: title, text, score, sentiment, engagement
- **Comment**: text, depth, sentiment, score
- **Subreddit**: aggregate metrics, community statistics

**Relationships:**
- `(User)-[:POSTED]->(Post)`
- `(User)-[:COMMENTED]->(Comment)`
- `(Comment)-[:REPLIES_TO]->(Post|Comment)`
- `(Post)-[:IN_SUBREDDIT]->(Subreddit)`
- `(User)-[:ACTIVE_IN]->(Subreddit)`
- `(User)-[:MENTIONS]->(User)`

### 4. Simple Queries (5)
1. Top 10 most active users
2. Posts in a subreddit sorted by score
3. All comments by a specific user
4. Post counts per subreddit
5. Highly positive posts (sentiment > 0.5)

### 5. Complex Queries (10)
1. **User Influence (PageRank)**: Identify most influential users
2. **Conversation Threads**: Find deepest discussion chains
3. **Cross-Subreddit Networks**: Users bridging multiple communities
4. **Sentiment Propagation**: How sentiment flows through threads
5. **Viral Cascades**: Posts that triggered information cascades
6. **User Similarity**: Find users with similar patterns
7. **Temporal Analysis**: Discussion evolution over time
8. **Community Clusters**: Detect echo chambers
9. **Participation Networks**: User-to-user interaction patterns
10. **Content Recommendation**: Suggest similar posts via graph structure

### 6. Stunning Visualizations
- **Interactive Network Graphs** (pyvis): User interactions, subreddit connections
- **Comment Thread Trees**: Hierarchical discussion visualization
- **Influence Heatmaps**: User influence and centrality
- **Sentiment Flow Charts**: Sentiment propagation patterns
- **Viral Cascade Plots**: Information spread analysis
- **Community Structure**: Cluster identification and characteristics

## 📋 Prerequisites

### Software Requirements
- Python 3.8+
- Neo4j Community Edition 5.x
- Reddit API credentials

### Neo4j Installation

**Windows:**
```powershell
# Download from https://neo4j.com/download/
# Or use Chocolatey
choco install neo4j-community
```

**Mac/Linux:**
```bash
# Using Homebrew (Mac)
brew install neo4j

# Or download from https://neo4j.com/download/
```

**Start Neo4j:**
```bash
neo4j start
# Access at http://localhost:7474
# Default credentials: neo4j / neo4j (change on first login)
```

### Reddit API Setup

1. Go to https://www.reddit.com/prefs/apps
2. Click "Create App" or "Create Another App"
3. Select "script" type
4. Note down your `client_id` and `client_secret`

## 🚀 Installation

### 1. Clone/Download Project
```bash
cd assignment1
```

### 2. Create Virtual Environment (Recommended)
```powershell
# Windows
python -m venv venv
.\venv\Scripts\activate

# Mac/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Download NLTK Data
```python
python -c "import nltk; nltk.download('vader_lexicon')"
```

### 5. Configure Credentials

Edit `config/config.yaml`:
```yaml
reddit:
  client_id: "YOUR_REDDIT_CLIENT_ID"
  client_secret: "YOUR_REDDIT_CLIENT_SECRET"
  user_agent: "RedditGraphAnalytics/1.0"

neo4j:
  uri: "bolt://localhost:7687"
  user: "neo4j"
  password: "YOUR_NEO4J_PASSWORD"
```

## 🎮 Usage

### Quick Start (Full Pipeline)
```bash
python main.py --all
```

This will:
1. Collect Reddit data
2. Clean and preprocess
3. Perform EDA
4. Load into Neo4j
5. Run all queries
6. Generate visualizations

### Step-by-Step Execution

```bash
# 1. Collect data
python main.py --collect

# 2. Process data
python main.py --ingest --preprocess

# 3. Analyze data
python main.py --eda

# 4. Load into Neo4j
python main.py --neo4j

# 5. Run queries
python main.py --queries

# 6. Create visualizations
python main.py --viz
```

### Individual Module Execution

```bash
# Data collection only
python src/data_collection.py

# EDA only
python src/eda_analysis.py

# Simple queries only
python src/simple_queries.py

# Complex queries only
python src/complex_queries.py

# Visualizations only
python src/visualization.py
```

## 📊 Output

### Data Files
- `data/raw/`: Raw Reddit JSON data
- `data/processed/`: Cleaned CSV files

### Query Results
- `outputs/results/`: CSV files with query results
- `outputs/results/*_summary.json`: Statistical summaries

### Visualizations
- `outputs/figures/*.png`: Statistical plots and charts
- `outputs/figures/*.html`: Interactive network graphs

## 📁 Project Structure

```
assignment1/
├── config/
│   ├── config.yaml           # Configuration file
│   └── .env.example          # Environment variables template
├── data/
│   ├── raw/                  # Raw Reddit data (JSON)
│   └── processed/            # Cleaned data (CSV)
├── src/
│   ├── data_collection.py    # PRAW data streaming
│   ├── data_ingestion.py     # Data cleaning pipeline
│   ├── preprocessing.py      # Feature engineering & sentiment
│   ├── eda_analysis.py       # Statistical analysis
│   ├── neo4j_loader.py       # Graph database loading
│   ├── simple_queries.py     # Basic Cypher queries
│   ├── complex_queries.py    # Advanced graph algorithms
│   └── visualization.py      # Network & statistical viz
├── outputs/
│   ├── figures/              # All visualizations
│   └── results/              # Query results
├── requirements.txt          # Python dependencies
├── main.py                   # Pipeline orchestration
├── README.md                 # This file
└── plan.md                   # Project requirements
```

## 🔬 Technical Highlights

### Data Engineering
- **Streaming Pipeline**: Real-time data collection with checkpointing
- **Data Quality**: Robust error handling and data validation
- **Scalability**: Batch processing for large datasets

### Graph Database
- **Optimized Schema**: Proper indexing and constraints
- **Efficient Queries**: Leverages graph algorithms
- **Rich Relationships**: Captures complex network structures

### Analytics
- **Sentiment Analysis**: VADER for social media text
- **Network Metrics**: Centrality, clustering, path analysis
- **Statistical Rigor**: Correlation analysis, significance testing

### Visualization
- **Interactive Graphs**: Pyvis for explorable networks
- **Professional Plots**: Matplotlib/Seaborn for publication-quality figures
- **Insightful**: Clear communication of complex patterns

## 📈 Sample Insights

The platform can reveal:
- **Influential Users**: Who drives conversations?
- **Viral Content**: What triggers cascades?
- **Community Dynamics**: How do subreddits differ?
- **Sentiment Patterns**: How does sentiment propagate?
- **Cross-Community Bridges**: Who connects different groups?
- **Temporal Trends**: When is engagement highest?

## 🛠️ Troubleshooting

### Reddit API Issues
```python
# Check API credentials
python -c "import praw; reddit = praw.Reddit(...); print(reddit.user.me())"
```

### Neo4j Connection Issues
```bash
# Check if Neo4j is running
neo4j status

# Restart Neo4j
neo4j restart
```

### Missing Data
If visualizations show no data:
1. Ensure data collection completed
2. Check `data/raw/reddit_data_latest.json` exists
3. Verify preprocessing ran successfully
4. Confirm Neo4j loaded data

## 🔮 Future Enhancements

- Real-time streaming dashboard with Plotly Dash
- Apache Kafka integration for true streaming
- Machine learning for content classification
- Network prediction algorithms
- Multi-language sentiment analysis
- Docker containerization

## 📚 Technologies Used

- **Python 3.8+**: Core programming language
- **PRAW**: Reddit API wrapper
- **Neo4j**: Graph database
- **pandas/numpy**: Data manipulation
- **VADER**: Sentiment analysis
- **networkx**: Network analysis
- **pyvis**: Interactive graph visualization
- **matplotlib/seaborn/plotly**: Statistical visualization
- **scipy**: Statistical testing

## 👨‍💻 Author

Muhammad Bilal
Big Data Analytics Project
7th Semester

## 📄 License

This project is for educational purposes.

## 🙏 Acknowledgments

- Reddit API for data access
- Neo4j for graph database platform
- PRAW developers for excellent API wrapper
- Open source community for amazing tools

---

**Made with ❤️ and lots of ☕**

*This project demonstrates production-ready big data engineering and graph analytics skills.*

