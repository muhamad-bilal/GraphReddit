"""
Simple Cypher Queries for Neo4j
Demonstrates basic graph database queries
"""

from neo4j import GraphDatabase
import yaml
import pandas as pd
from pathlib import Path
import logging
import json

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class SimpleQueries:
    """Simple Neo4j queries"""
    
    def __init__(self, config_path='config/config.yaml'):
        """Initialize Neo4j connection"""
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        self.driver = GraphDatabase.driver(
            config['neo4j']['uri'],
            auth=(config['neo4j']['user'], config['neo4j']['password'])
        )
        
        self.results_dir = Path('outputs/results')
        self.results_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Connected to Neo4j for simple queries")
    
    def close(self):
        """Close Neo4j connection"""
        self.driver.close()
    
    def query_1_top_active_users(self, limit=10):
        """
        Query 1: Find top 10 most active users by post count
        
        Returns:
            DataFrame with top active users
        """
        logger.info("Query 1: Finding top active users...")
        
        query = """
        MATCH (u:User)
        RETURN u.username as username,
               u.post_count as posts,
               u.comment_count as comments,
               u.total_activity as total_activity,
               u.total_karma as karma,
               u.user_type as user_type
        ORDER BY u.post_count DESC
        LIMIT $limit
        """
        
        with self.driver.session() as session:
            result = session.run(query, limit=limit)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Found {len(df)} top active users")
        return df
    
    def query_2_posts_by_subreddit(self, subreddit_name, limit=50):
        """
        Query 2: Get all posts in a specific subreddit sorted by score
        
        Args:
            subreddit_name: Name of subreddit
            limit: Maximum number of posts to return
        
        Returns:
            DataFrame with posts
        """
        logger.info(f"Query 2: Finding posts in r/{subreddit_name}...")
        
        query = """
        MATCH (p:Post)-[:IN_SUBREDDIT]->(s:Subreddit {name: $subreddit})
        MATCH (u:User)-[:POSTED]->(p)
        RETURN p.id as post_id,
               p.title as title,
               u.username as author,
               p.score as score,
               p.num_comments as num_comments,
               p.sentiment_label as sentiment,
               p.created_utc as created_at
        ORDER BY p.score DESC
        LIMIT $limit
        """
        
        with self.driver.session() as session:
            result = session.run(query, subreddit=subreddit_name, limit=limit)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Found {len(df)} posts in r/{subreddit_name}")
        return df
    
    def query_3_comments_by_user(self, username, limit=50):
        """
        Query 3: Find all comments by a specific user
        
        Args:
            username: Username to search for
            limit: Maximum number of comments to return
        
        Returns:
            DataFrame with comments
        """
        logger.info(f"Query 3: Finding comments by u/{username}...")
        
        query = """
        MATCH (u:User {username: $username})-[:COMMENTED]->(c:Comment)
        RETURN c.id as comment_id,
               c.text as text,
               c.score as score,
               c.sentiment_label as sentiment,
               c.depth as depth,
               c.created_utc as created_at
        ORDER BY c.score DESC
        LIMIT $limit
        """
        
        with self.driver.session() as session:
            result = session.run(query, username=username, limit=limit)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Found {len(df)} comments by u/{username}")
        return df
    
    def query_4_posts_per_subreddit(self):
        """
        Query 4: Count total posts per subreddit
        
        Returns:
            DataFrame with post counts per subreddit
        """
        logger.info("Query 4: Counting posts per subreddit...")
        
        query = """
        MATCH (p:Post)-[:IN_SUBREDDIT]->(s:Subreddit)
        RETURN s.name as subreddit,
               count(p) as post_count,
               avg(p.score) as avg_score,
               avg(p.num_comments) as avg_comments,
               avg(p.sentiment_compound) as avg_sentiment
        ORDER BY post_count DESC
        """
        
        with self.driver.session() as session:
            result = session.run(query)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Found statistics for {len(df)} subreddits")
        return df
    
    def query_5_positive_posts(self, min_sentiment=0.5, limit=50):
        """
        Query 5: Find posts with high positive sentiment
        
        Args:
            min_sentiment: Minimum sentiment score (0 to 1)
            limit: Maximum number of posts to return
        
        Returns:
            DataFrame with positive posts
        """
        logger.info(f"Query 5: Finding posts with sentiment > {min_sentiment}...")
        
        query = """
        MATCH (p:Post)-[:IN_SUBREDDIT]->(s:Subreddit)
        MATCH (u:User)-[:POSTED]->(p)
        WHERE p.sentiment_compound > $min_sentiment
        RETURN p.id as post_id,
               p.title as title,
               u.username as author,
               s.name as subreddit,
               p.score as score,
               p.sentiment_compound as sentiment_score,
               p.sentiment_label as sentiment_label,
               p.num_comments as num_comments
        ORDER BY p.sentiment_compound DESC
        LIMIT $limit
        """
        
        with self.driver.session() as session:
            result = session.run(query, min_sentiment=min_sentiment, limit=limit)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Found {len(df)} highly positive posts")
        return df
    
    def run_all_simple_queries(self):
        """
        Run all simple queries and save results
        
        Returns:
            Dictionary with all query results
        """
        logger.info("Running all simple queries...")
        
        results = {}
        
        # Query 1: Top active users
        results['top_active_users'] = self.query_1_top_active_users(limit=10)
        results['top_active_users'].to_csv(
            self.results_dir / 'simple_query_1_top_users.csv', index=False
        )
        
        # Query 2: Posts by subreddit (run for first subreddit)
        with self.driver.session() as session:
            subreddits = session.run("MATCH (s:Subreddit) RETURN s.name as name LIMIT 1").data()
            if subreddits:
                subreddit_name = subreddits[0]['name']
                results['posts_by_subreddit'] = self.query_2_posts_by_subreddit(subreddit_name, limit=50)
                results['posts_by_subreddit'].to_csv(
                    self.results_dir / f'simple_query_2_posts_{subreddit_name}.csv', index=False
                )
        
        # Query 3: Comments by user (run for most active user)
        top_user = results['top_active_users'].iloc[0]['username'] if len(results['top_active_users']) > 0 else None
        if top_user:
            results['comments_by_user'] = self.query_3_comments_by_user(top_user, limit=50)
            results['comments_by_user'].to_csv(
                self.results_dir / f'simple_query_3_comments_{top_user}.csv', index=False
            )
        
        # Query 4: Posts per subreddit
        results['posts_per_subreddit'] = self.query_4_posts_per_subreddit()
        results['posts_per_subreddit'].to_csv(
            self.results_dir / 'simple_query_4_subreddit_stats.csv', index=False
        )
        
        # Query 5: Positive posts
        results['positive_posts'] = self.query_5_positive_posts(min_sentiment=0.5, limit=50)
        results['positive_posts'].to_csv(
            self.results_dir / 'simple_query_5_positive_posts.csv', index=False
        )
        
        # Save summary
        summary = {
            'query_1_top_users_count': len(results['top_active_users']),
            'query_2_posts_found': len(results.get('posts_by_subreddit', [])),
            'query_3_comments_found': len(results.get('comments_by_user', [])),
            'query_4_subreddits_analyzed': len(results['posts_per_subreddit']),
            'query_5_positive_posts_found': len(results['positive_posts'])
        }
        
        with open(self.results_dir / 'simple_queries_summary.json', 'w') as f:
            json.dump(summary, f, indent=2)
        
        logger.info("All simple queries completed!")
        
        return results


def main():
    """Main function"""
    queries = SimpleQueries()
    
    try:
        results = queries.run_all_simple_queries()
        
        print("\n" + "="*60)
        print("SIMPLE QUERIES RESULTS")
        print("="*60)
        
        print("\nQuery 1: Top 10 Active Users")
        print(results['top_active_users'].to_string(index=False))
        
        print("\nQuery 4: Posts Per Subreddit")
        print(results['posts_per_subreddit'].to_string(index=False))
        
        print(f"\nQuery 5: Found {len(results['positive_posts'])} highly positive posts")
        
        print("\nAll results saved to outputs/results/")
        
    finally:
        queries.close()


if __name__ == '__main__':
    main()

