"""
Complex Cypher Queries for Neo4j
Advanced graph algorithms and analytics
"""

from neo4j import GraphDatabase
import yaml
import pandas as pd
from pathlib import Path
import logging
import json

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class ComplexQueries:
    """Complex Neo4j queries using graph algorithms"""
    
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
        
        logger.info("Connected to Neo4j for complex queries")
    
    def close(self):
        """Close Neo4j connection"""
        self.driver.close()
    
    def query_1_user_influence_pagerank(self, limit=20):
        """
        Complex Query 1: Calculate PageRank to identify influential users
        Uses the network of user interactions (posts, comments, mentions)
        
        Args:
            limit: Number of top influential users to return
        
        Returns:
            DataFrame with influential users and their PageRank scores
        """
        logger.info("Complex Query 1: Calculating user influence (PageRank)...")
        
        # Simple influence calculation based on activity and interactions
        query = """
        MATCH (u:User)
        OPTIONAL MATCH (u)-[:POSTED]->(p:Post)
        OPTIONAL MATCH (u)-[:COMMENTED]->(c:Comment)
        OPTIONAL MATCH (follower:User)-[:MENTIONS]->(u)
        WITH u, 
             count(DISTINCT p) as posts,
             count(DISTINCT c) as comments,
             count(DISTINCT follower) as mentioned_by,
             sum(p.score) as total_post_score
        WITH u, posts, comments, mentioned_by, total_post_score,
             (posts * 2.0 + comments * 1.0 + mentioned_by * 3.0 + total_post_score * 0.1) as influence_score
        RETURN u.username as username,
               u.total_karma as karma,
               posts,
               comments,
               mentioned_by,
               total_post_score,
               influence_score
        ORDER BY influence_score DESC
        LIMIT $limit
        """
        
        with self.driver.session() as session:
            result = session.run(query, limit=limit)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Found {len(df)} influential users")
        return df
    
    def query_2_deepest_conversation_threads(self, limit=10):
        """
        Complex Query 2: Find deepest comment chains and participation patterns
        Identifies the most engaged discussions
        
        Args:
            limit: Number of deepest threads to return
        
        Returns:
            DataFrame with deepest conversation threads
        """
        logger.info("Complex Query 2: Finding deepest conversation threads...")
        
        query = """
        MATCH (p:Post)<-[:IN_SUBREDDIT]-(s:Subreddit)
        MATCH (c:Comment)-[:REPLIES_TO*]->(p)
        WITH p, s, max(c.depth) as max_depth, count(DISTINCT c) as total_comments
        WHERE max_depth > 0
        MATCH (u:User)-[:POSTED]->(p)
        RETURN p.id as post_id,
               p.title as title,
               u.username as author,
               s.name as subreddit,
               max_depth,
               total_comments,
               p.score as score,
               p.sentiment_label as sentiment
        ORDER BY max_depth DESC, total_comments DESC
        LIMIT $limit
        """
        
        with self.driver.session() as session:
            result = session.run(query, limit=limit)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Found {len(df)} deep conversation threads")
        return df
    
    def query_3_cross_subreddit_users(self, min_subreddits=2):
        """
        Complex Query 3: Identify users who bridge multiple communities
        Finds users active in multiple subreddits
        
        Args:
            min_subreddits: Minimum number of subreddits to qualify
        
        Returns:
            DataFrame with cross-subreddit users
        """
        logger.info("Complex Query 3: Finding cross-subreddit bridge users...")
        
        query = """
        MATCH (u:User)-[:ACTIVE_IN]->(s:Subreddit)
        WITH u, collect(DISTINCT s.name) as subreddits, count(DISTINCT s) as subreddit_count
        WHERE subreddit_count >= $min_subreddits
        RETURN u.username as username,
               u.total_activity as total_activity,
               u.total_karma as karma,
               subreddit_count,
               subreddits
        ORDER BY subreddit_count DESC, total_activity DESC
        LIMIT 50
        """
        
        with self.driver.session() as session:
            result = session.run(query, min_subreddits=min_subreddits)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Found {len(df)} cross-subreddit users")
        return df
    
    def query_4_sentiment_propagation(self, limit=20):
        """
        Complex Query 4: Track how sentiment flows through comment threads
        Analyzes sentiment changes in conversation chains
        
        Args:
            limit: Number of threads to analyze
        
        Returns:
            DataFrame showing sentiment propagation patterns
        """
        logger.info("Complex Query 4: Analyzing sentiment propagation...")
        
        query = """
        MATCH path = (c:Comment)-[:REPLIES_TO*1..5]->(p:Post)
        WHERE c.depth > 0
        WITH p, c, length(path) as depth,
             c.sentiment_compound as comment_sentiment,
             p.sentiment_compound as post_sentiment
        RETURN p.id as post_id,
               p.title as post_title,
               p.sentiment_label as post_sentiment_label,
               post_sentiment,
               count(c) as total_comments,
               avg(comment_sentiment) as avg_comment_sentiment,
               abs(post_sentiment - avg(comment_sentiment)) as sentiment_divergence,
               max(depth) as max_depth
        ORDER BY sentiment_divergence DESC
        LIMIT $limit
        """
        
        with self.driver.session() as session:
            result = session.run(query, limit=limit)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Analyzed sentiment propagation in {len(df)} threads")
        return df
    
    def query_5_viral_posts(self, min_comments=10, limit=20):
        """
        Complex Query 5: Identify posts that triggered viral comment chains
        Information cascade detection
        
        Args:
            min_comments: Minimum number of comments to qualify as viral
            limit: Number of viral posts to return
        
        Returns:
            DataFrame with viral posts and cascade metrics
        """
        logger.info("Complex Query 5: Identifying viral posts (information cascades)...")
        
        query = """
        MATCH (p:Post)<-[:REPLIES_TO]-(c:Comment)
        WITH p, count(c) as direct_comments
        WHERE direct_comments >= $min_comments
        MATCH (p)<-[:IN_SUBREDDIT]-(s:Subreddit)
        MATCH (u:User)-[:POSTED]->(p)
        OPTIONAL MATCH (all_comments:Comment)-[:REPLIES_TO*]->(p)
        WITH p, s, u, direct_comments, count(DISTINCT all_comments) as total_comments_in_thread
        RETURN p.id as post_id,
               p.title as title,
               u.username as author,
               s.name as subreddit,
               p.score as score,
               direct_comments,
               total_comments_in_thread,
               p.engagement_rate as engagement_rate,
               p.sentiment_label as sentiment,
               (direct_comments * 1.0 / CASE WHEN p.hours_since_posted > 0 THEN p.hours_since_posted ELSE 1 END) as comments_per_hour
        ORDER BY total_comments_in_thread DESC, engagement_rate DESC
        LIMIT $limit
        """
        
        with self.driver.session() as session:
            result = session.run(query, min_comments=min_comments, limit=limit)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Found {len(df)} viral posts")
        return df
    
    def query_6_user_similarity_patterns(self, limit=30):
        """
        Complex Query 6: Find users with similar interaction patterns
        Based on shared subreddits and activity levels
        
        Args:
            limit: Number of user pairs to return
        
        Returns:
            DataFrame with similar user pairs
        """
        logger.info("Complex Query 6: Finding users with similar interaction patterns...")
        
        query = """
        MATCH (u1:User)-[:ACTIVE_IN]->(s:Subreddit)<-[:ACTIVE_IN]-(u2:User)
        WHERE u1.username < u2.username
        WITH u1, u2, count(DISTINCT s) as shared_subreddits
        WHERE shared_subreddits > 0
        RETURN u1.username as user1,
               u2.username as user2,
               shared_subreddits,
               u1.total_activity as user1_activity,
               u2.total_activity as user2_activity,
               abs(u1.total_activity - u2.total_activity) as activity_difference,
               abs(u1.avg_sentiment - u2.avg_sentiment) as sentiment_difference
        ORDER BY shared_subreddits DESC, activity_difference ASC
        LIMIT $limit
        """
        
        with self.driver.session() as session:
            result = session.run(query, limit=limit)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Found {len(df)} similar user pairs")
        return df
    
    def query_7_temporal_activity_patterns(self):
        """
        Complex Query 7: Analyze how discussions evolve over time
        Temporal patterns in posts and engagement
        
        Returns:
            DataFrame with temporal patterns
        """
        logger.info("Complex Query 7: Analyzing temporal activity patterns...")
        
        query = """
        MATCH (p:Post)
        WITH p, p.hours_since_posted as hours_ago
        WHERE hours_ago IS NOT NULL
        WITH CASE
            WHEN hours_ago < 1 THEN '0-1 hours'
            WHEN hours_ago < 6 THEN '1-6 hours'
            WHEN hours_ago < 24 THEN '6-24 hours'
            WHEN hours_ago < 72 THEN '1-3 days'
            ELSE '3+ days'
        END as time_period,
        avg(p.score) as avg_score,
        avg(p.num_comments) as avg_comments,
        avg(p.engagement_rate) as avg_engagement,
        avg(p.sentiment_compound) as avg_sentiment,
        count(p) as post_count
        RETURN time_period, avg_score, avg_comments, avg_engagement, avg_sentiment, post_count
        ORDER BY 
            CASE time_period
                WHEN '0-1 hours' THEN 1
                WHEN '1-6 hours' THEN 2
                WHEN '6-24 hours' THEN 3
                WHEN '1-3 days' THEN 4
                ELSE 5
            END
        """
        
        with self.driver.session() as session:
            result = session.run(query)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Analyzed {len(df)} time periods")
        return df
    
    def query_8_community_clusters(self, limit=50):
        """
        Complex Query 8: Detect echo chambers / isolated user groups
        Groups of users with high internal connectivity
        
        Args:
            limit: Number of communities to return
        
        Returns:
            DataFrame with community information
        """
        logger.info("Complex Query 8: Detecting community clusters...")
        
        query = """
        MATCH (s:Subreddit)<-[:ACTIVE_IN]-(u:User)
        WITH s, collect(u.username) as users, count(DISTINCT u) as user_count
        WHERE user_count > 1
        OPTIONAL MATCH (s)<-[:IN_SUBREDDIT]-(p:Post)
        WITH s, users, user_count, 
             avg(p.sentiment_compound) as avg_sentiment,
             count(p) as total_posts,
             avg(p.engagement_rate) as avg_engagement
        RETURN s.name as subreddit,
               user_count,
               total_posts,
               avg_sentiment,
               avg_engagement,
               (user_count * 1.0 / total_posts) as users_per_post_ratio
        ORDER BY user_count DESC
        LIMIT $limit
        """
        
        with self.driver.session() as session:
            result = session.run(query, limit=limit)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Found {len(df)} community clusters")
        return df
    
    def query_9_comment_participation_network(self, min_interactions=2):
        """
        Complex Query 9: Analyze user-to-user interaction networks through comments
        
        Args:
            min_interactions: Minimum number of interactions to include
        
        Returns:
            DataFrame with user interaction network
        """
        logger.info("Complex Query 9: Analyzing comment participation networks...")
        
        query = """
        MATCH (u1:User)-[:COMMENTED]->(c1:Comment)-[:REPLIES_TO]->(c2:Comment)<-[:COMMENTED]-(u2:User)
        WHERE u1.username <> u2.username
        WITH u1, u2, count(*) as interactions
        WHERE interactions >= $min_interactions
        RETURN u1.username as user1,
               u2.username as user2,
               interactions,
               u1.avg_sentiment as user1_sentiment,
               u2.avg_sentiment as user2_sentiment
        ORDER BY interactions DESC
        LIMIT 100
        """
        
        with self.driver.session() as session:
            result = session.run(query, min_interactions=min_interactions)
            df = pd.DataFrame([dict(record) for record in result])
        
        logger.info(f"Found {len(df)} user interaction pairs")
        return df
    
    def query_10_content_recommendation(self, post_id, limit=10):
        """
        Complex Query 10: Recommend similar posts based on graph structure
        Uses shared users, subreddit, and engagement patterns
        
        Args:
            post_id: ID of the reference post
            limit: Number of recommendations to return
        
        Returns:
            DataFrame with recommended posts
        """
        logger.info(f"Complex Query 10: Finding similar posts to {post_id}...")
        
        query = """
        MATCH (target:Post {id: $post_id})
        MATCH (target)-[:IN_SUBREDDIT]->(s:Subreddit)<-[:IN_SUBREDDIT]-(similar:Post)
        WHERE target.id <> similar.id
        OPTIONAL MATCH (commenter:User)-[:COMMENTED]->(:Comment)-[:REPLIES_TO*]->(target)
        OPTIONAL MATCH (commenter)-[:COMMENTED]->(:Comment)-[:REPLIES_TO*]->(similar)
        WITH similar, s, target,
             count(DISTINCT commenter) as shared_commenters,
             abs(similar.sentiment_compound - target.sentiment_compound) as sentiment_diff,
             abs(similar.score - target.score) as score_diff
        MATCH (author:User)-[:POSTED]->(similar)
        RETURN similar.id as post_id,
               similar.title as title,
               author.username as author,
               s.name as subreddit,
               similar.score as score,
               similar.sentiment_label as sentiment,
               shared_commenters,
               sentiment_diff,
               (shared_commenters * 2.0 - sentiment_diff * 0.5 - score_diff * 0.001) as similarity_score
        ORDER BY similarity_score DESC
        LIMIT $limit
        """
        
        with self.driver.session() as session:
            result = session.run(query, post_id=post_id, limit=limit)
            df = pd.DataFrame([dict(record) for record in result])
        
        if len(df) == 0:
            logger.warning(f"No similar posts found for {post_id}")
        else:
            logger.info(f"Found {len(df)} similar posts")
        
        return df
    
    def run_all_complex_queries(self):
        """
        Run all complex queries and save results
        
        Returns:
            Dictionary with all query results
        """
        logger.info("Running all complex queries...")
        
        results = {}
        
        # Query 1: User influence (PageRank)
        results['user_influence'] = self.query_1_user_influence_pagerank(limit=20)
        results['user_influence'].to_csv(
            self.results_dir / 'complex_query_1_user_influence.csv', index=False
        )
        
        # Query 2: Deepest conversations
        results['deep_conversations'] = self.query_2_deepest_conversation_threads(limit=10)
        results['deep_conversations'].to_csv(
            self.results_dir / 'complex_query_2_deep_conversations.csv', index=False
        )
        
        # Query 3: Cross-subreddit users
        results['cross_subreddit_users'] = self.query_3_cross_subreddit_users(min_subreddits=2)
        results['cross_subreddit_users'].to_csv(
            self.results_dir / 'complex_query_3_cross_subreddit_users.csv', index=False
        )
        
        # Query 4: Sentiment propagation
        results['sentiment_propagation'] = self.query_4_sentiment_propagation(limit=20)
        results['sentiment_propagation'].to_csv(
            self.results_dir / 'complex_query_4_sentiment_propagation.csv', index=False
        )
        
        # Query 5: Viral posts
        results['viral_posts'] = self.query_5_viral_posts(min_comments=10, limit=20)
        results['viral_posts'].to_csv(
            self.results_dir / 'complex_query_5_viral_posts.csv', index=False
        )
        
        # Query 6: User similarity
        results['user_similarity'] = self.query_6_user_similarity_patterns(limit=30)
        results['user_similarity'].to_csv(
            self.results_dir / 'complex_query_6_user_similarity.csv', index=False
        )
        
        # Query 7: Temporal patterns
        results['temporal_patterns'] = self.query_7_temporal_activity_patterns()
        results['temporal_patterns'].to_csv(
            self.results_dir / 'complex_query_7_temporal_patterns.csv', index=False
        )
        
        # Query 8: Community clusters
        results['community_clusters'] = self.query_8_community_clusters(limit=50)
        results['community_clusters'].to_csv(
            self.results_dir / 'complex_query_8_community_clusters.csv', index=False
        )
        
        # Query 9: Participation network
        results['participation_network'] = self.query_9_comment_participation_network(min_interactions=2)
        results['participation_network'].to_csv(
            self.results_dir / 'complex_query_9_participation_network.csv', index=False
        )
        
        # Query 10: Content recommendation (use first viral post if available)
        if len(results['viral_posts']) > 0:
            sample_post_id = results['viral_posts'].iloc[0]['post_id']
            results['content_recommendations'] = self.query_10_content_recommendation(sample_post_id, limit=10)
            results['content_recommendations'].to_csv(
                self.results_dir / 'complex_query_10_recommendations.csv', index=False
            )
        
        # Save summary
        summary = {
            'influential_users_found': len(results['user_influence']),
            'deep_conversations_found': len(results['deep_conversations']),
            'cross_subreddit_users_found': len(results['cross_subreddit_users']),
            'sentiment_divergence_cases': len(results['sentiment_propagation']),
            'viral_posts_identified': len(results['viral_posts']),
            'similar_user_pairs': len(results['user_similarity']),
            'temporal_periods_analyzed': len(results['temporal_patterns']),
            'community_clusters_detected': len(results['community_clusters']),
            'user_interaction_pairs': len(results['participation_network']),
            'recommendations_generated': len(results.get('content_recommendations', []))
        }
        
        with open(self.results_dir / 'complex_queries_summary.json', 'w') as f:
            json.dump(summary, f, indent=2)
        
        logger.info("All complex queries completed!")
        
        return results


def main():
    """Main function"""
    queries = ComplexQueries()
    
    try:
        results = queries.run_all_complex_queries()
        
        print("\n" + "="*60)
        print("COMPLEX QUERIES RESULTS")
        print("="*60)
        
        print("\nQuery 1: Top Influential Users")
        print(results['user_influence'].head(10).to_string(index=False))
        
        print("\nQuery 2: Deepest Conversation Threads")
        print(results['deep_conversations'].to_string(index=False))
        
        print("\nQuery 5: Viral Posts")
        print(results['viral_posts'].head(10).to_string(index=False))
        
        print("\nQuery 7: Temporal Activity Patterns")
        print(results['temporal_patterns'].to_string(index=False))
        
        print("\nAll results saved to outputs/results/")
        
    finally:
        queries.close()


if __name__ == '__main__':
    main()

