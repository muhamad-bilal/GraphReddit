"""
Neo4j Graph Database Loader
Creates graph schema and loads Reddit data into Neo4j
"""

import pandas as pd
from neo4j import GraphDatabase
import yaml
from pathlib import Path
import logging
from tqdm import tqdm
import time

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class Neo4jLoader:
    """Loads Reddit data into Neo4j graph database"""
    
    def __init__(self, config_path='config/config.yaml', processed_data_dir='data/processed'):
        """Initialize Neo4j connection"""
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        self.uri = config['neo4j']['uri']
        self.user = config['neo4j']['user']
        self.password = config['neo4j']['password']
        
        self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        self.processed_dir = Path(processed_data_dir)
        
        logger.info(f"Connected to Neo4j at {self.uri}")
    
    def close(self):
        """Close Neo4j connection"""
        self.driver.close()
        logger.info("Neo4j connection closed")
    
    def clear_database(self):
        """Clear all nodes and relationships from the database"""
        logger.info("Clearing database...")
        
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
        
        logger.info("Database cleared")
    
    def create_indexes(self):
        """Create indexes for better query performance"""
        logger.info("Creating indexes...")
        
        with self.driver.session() as session:
            # Create constraints and indexes
            indexes = [
                "CREATE CONSTRAINT user_username IF NOT EXISTS FOR (u:User) REQUIRE u.username IS UNIQUE",
                "CREATE CONSTRAINT post_id IF NOT EXISTS FOR (p:Post) REQUIRE p.id IS UNIQUE",
                "CREATE CONSTRAINT comment_id IF NOT EXISTS FOR (c:Comment) REQUIRE c.id IS UNIQUE",
                "CREATE CONSTRAINT subreddit_name IF NOT EXISTS FOR (s:Subreddit) REQUIRE s.name IS UNIQUE",
                "CREATE INDEX post_score IF NOT EXISTS FOR (p:Post) ON (p.score)",
                "CREATE INDEX post_sentiment IF NOT EXISTS FOR (p:Post) ON (p.sentiment_compound)",
                "CREATE INDEX comment_score IF NOT EXISTS FOR (c:Comment) ON (c.score)",
                "CREATE INDEX user_karma IF NOT EXISTS FOR (u:User) ON (u.total_karma)"
            ]
            
            for index_query in indexes:
                try:
                    session.run(index_query)
                    logger.info(f"  Created: {index_query.split()[1]}")
                except Exception as e:
                    logger.warning(f"  Index may already exist: {e}")
        
        logger.info("Indexes created")
    
    def load_users(self, users_df):
        """
        Load users as nodes
        
        Args:
            users_df: Users DataFrame
        """
        logger.info(f"Loading {len(users_df)} users...")
        
        with self.driver.session() as session:
            for _, user in tqdm(users_df.iterrows(), total=len(users_df), desc="Loading users"):
                session.run("""
                    MERGE (u:User {username: $username})
                    SET u.id = $id,
                        u.account_age_days = $account_age_days,
                        u.link_karma = $link_karma,
                        u.comment_karma = $comment_karma,
                        u.total_karma = $total_karma,
                        u.is_employee = $is_employee,
                        u.is_mod = $is_mod,
                        u.is_gold = $is_gold,
                        u.verified = $verified,
                        u.post_count = $post_count,
                        u.comment_count = $comment_count,
                        u.total_activity = $total_activity,
                        u.user_type = $user_type,
                        u.is_likely_bot = $is_likely_bot,
                        u.avg_sentiment = $avg_sentiment
                """, **user.to_dict())
        
        logger.info("Users loaded")
    
    def load_subreddits(self, subreddits_df):
        """
        Load subreddits as nodes
        
        Args:
            subreddits_df: Subreddits DataFrame
        """
        logger.info(f"Loading {len(subreddits_df)} subreddits...")
        
        with self.driver.session() as session:
            for _, subreddit in subreddits_df.iterrows():
                session.run("""
                    MERGE (s:Subreddit {name: $name})
                    SET s.total_posts = $total_posts,
                        s.unique_users = $unique_users,
                        s.total_comments = $total_comments
                """, **subreddit.to_dict())
        
        logger.info("Subreddits loaded")
    
    def load_posts(self, posts_df, batch_size=100):
        """
        Load posts as nodes and create relationships
        
        Args:
            posts_df: Posts DataFrame
            batch_size: Number of posts to load per batch
        """
        logger.info(f"Loading {len(posts_df)} posts...")
        
        with self.driver.session() as session:
            for i in tqdm(range(0, len(posts_df), batch_size), desc="Loading posts"):
                batch = posts_df.iloc[i:i+batch_size]
                
                for _, post in batch.iterrows():
                    # Create post node
                    session.run("""
                        MERGE (p:Post {id: $id})
                        SET p.title = $title,
                            p.text = $text,
                            p.score = $score,
                            p.upvote_ratio = $upvote_ratio,
                            p.num_comments = $num_comments,
                            p.created_utc = $created_utc,
                            p.url = $url,
                            p.is_self = $is_self,
                            p.awards = $awards,
                            p.text_length = $text_length,
                            p.sentiment_compound = $sentiment_compound,
                            p.sentiment_label = $sentiment_label,
                            p.engagement_rate = $engagement_rate,
                            p.engagement_level = $engagement_level
                    """, **post.to_dict())
                    
                    # Create relationship: User -> Post
                    session.run("""
                        MATCH (u:User {username: $author})
                        MATCH (p:Post {id: $id})
                        MERGE (u)-[:POSTED {timestamp: $created_utc}]->(p)
                    """, author=post['author'], id=post['id'], created_utc=post['created_utc'])
                    
                    # Create relationship: Post -> Subreddit
                    session.run("""
                        MATCH (p:Post {id: $id})
                        MATCH (s:Subreddit {name: $subreddit})
                        MERGE (p)-[:IN_SUBREDDIT]->(s)
                    """, id=post['id'], subreddit=post['subreddit'])
                    
                    # Create relationship: User -> Subreddit (active in)
                    session.run("""
                        MATCH (u:User {username: $author})
                        MATCH (s:Subreddit {name: $subreddit})
                        MERGE (u)-[r:ACTIVE_IN]->(s)
                        ON CREATE SET r.post_count = 1
                        ON MATCH SET r.post_count = COALESCE(r.post_count, 0) + 1
                    """, author=post['author'], subreddit=post['subreddit'])
        
        logger.info("Posts loaded")
    
    def load_comments(self, comments_df, batch_size=100):
        """
        Load comments as nodes and create relationships
        
        Args:
            comments_df: Comments DataFrame
            batch_size: Number of comments to load per batch
        """
        logger.info(f"Loading {len(comments_df)} comments...")
        
        with self.driver.session() as session:
            for i in tqdm(range(0, len(comments_df), batch_size), desc="Loading comments"):
                batch = comments_df.iloc[i:i+batch_size]
                
                for _, comment in batch.iterrows():
                    # Create comment node
                    session.run("""
                        MERGE (c:Comment {id: $id})
                        SET c.text = $text,
                            c.score = $score,
                            c.created_utc = $created_utc,
                            c.depth = $depth,
                            c.is_root = $is_root,
                            c.awards = $awards,
                            c.text_length = $text_length,
                            c.sentiment_compound = $sentiment_compound,
                            c.sentiment_label = $sentiment_label
                    """, **comment.to_dict())
                    
                    # Create relationship: User -> Comment
                    session.run("""
                        MATCH (u:User {username: $author})
                        MATCH (c:Comment {id: $id})
                        MERGE (u)-[:COMMENTED {timestamp: $created_utc}]->(c)
                    """, author=comment['author'], id=comment['id'], created_utc=comment['created_utc'])
                    
                    # Determine parent type and create relationship
                    parent_id = comment['parent_id']
                    
                    if comment['is_root']:
                        # Comment replies to a post
                        post_id = comment['post_id']
                        session.run("""
                            MATCH (c:Comment {id: $comment_id})
                            MATCH (p:Post {id: $post_id})
                            MERGE (c)-[:REPLIES_TO {timestamp: $created_utc}]->(p)
                        """, comment_id=comment['id'], post_id=post_id, created_utc=comment['created_utc'])
                    else:
                        # Comment replies to another comment
                        # Extract parent comment ID (remove 't1_' prefix if present)
                        parent_comment_id = parent_id.replace('t1_', '').replace('t3_', '')
                        
                        session.run("""
                            MATCH (c:Comment {id: $comment_id})
                            MATCH (parent:Comment {id: $parent_id})
                            MERGE (c)-[:REPLIES_TO {timestamp: $created_utc}]->(parent)
                        """, comment_id=comment['id'], parent_id=parent_comment_id, 
                                   created_utc=comment['created_utc'])
        
        logger.info("Comments loaded")
    
    def create_mention_relationships(self, posts_df, comments_df):
        """
        Create user mention relationships
        
        Args:
            posts_df: Posts DataFrame
            comments_df: Comments DataFrame
        """
        logger.info("Creating user mention relationships...")
        
        with self.driver.session() as session:
            # Mentions in posts
            for _, post in tqdm(posts_df.iterrows(), total=len(posts_df), desc="Post mentions"):
                if pd.notna(post.get('mentions')) and post['mentions']:
                    try:
                        mentions = eval(post['mentions']) if isinstance(post['mentions'], str) else post['mentions']
                        for mentioned_user in mentions:
                            session.run("""
                                MATCH (u1:User {username: $author})
                                MATCH (u2:User {username: $mentioned})
                                MATCH (p:Post {id: $post_id})
                                MERGE (u1)-[:MENTIONS {in_post: $post_id}]->(u2)
                            """, author=post['author'], mentioned=mentioned_user, post_id=post['id'])
                    except:
                        pass
            
            # Mentions in comments
            for _, comment in tqdm(comments_df.iterrows(), total=len(comments_df), desc="Comment mentions"):
                if pd.notna(comment.get('mentions')) and comment['mentions']:
                    try:
                        mentions = eval(comment['mentions']) if isinstance(comment['mentions'], str) else comment['mentions']
                        for mentioned_user in mentions:
                            session.run("""
                                MATCH (u1:User {username: $author})
                                MATCH (u2:User {username: $mentioned})
                                MATCH (c:Comment {id: $comment_id})
                                MERGE (u1)-[:MENTIONS {in_comment: $comment_id}]->(u2)
                            """, author=comment['author'], mentioned=mentioned_user, comment_id=comment['id'])
                    except:
                        pass
        
        logger.info("Mention relationships created")
    
    def load_all_data(self):
        """
        Load all data into Neo4j
        """
        logger.info("Starting data load into Neo4j...")
        
        # Load preprocessed data
        posts_df = pd.read_csv(self.processed_dir / 'posts_preprocessed.csv')
        comments_df = pd.read_csv(self.processed_dir / 'comments_preprocessed.csv')
        users_df = pd.read_csv(self.processed_dir / 'users_preprocessed.csv')
        subreddits_df = pd.read_csv(self.processed_dir / 'subreddits_preprocessed.csv')
        
        # Clear existing data
        self.clear_database()
        
        # Create indexes
        self.create_indexes()
        
        # Load nodes
        self.load_users(users_df)
        self.load_subreddits(subreddits_df)
        self.load_posts(posts_df)
        self.load_comments(comments_df)
        
        # Create additional relationships
        self.create_mention_relationships(posts_df, comments_df)
        
        logger.info("All data loaded successfully!")
        
        # Print summary
        self.print_database_summary()
    
    def print_database_summary(self):
        """Print database statistics"""
        logger.info("Database Summary:")
        
        with self.driver.session() as session:
            # Count nodes
            node_counts = session.run("""
                MATCH (n)
                RETURN labels(n)[0] as label, count(n) as count
            """).data()
            
            print("\nNodes:")
            for item in node_counts:
                print(f"  {item['label']}: {item['count']}")
            
            # Count relationships
            rel_counts = session.run("""
                MATCH ()-[r]->()
                RETURN type(r) as type, count(r) as count
            """).data()
            
            print("\nRelationships:")
            for item in rel_counts:
                print(f"  {item['type']}: {item['count']}")


def main():
    """Main function"""
    loader = Neo4jLoader()
    
    try:
        loader.load_all_data()
    finally:
        loader.close()


if __name__ == '__main__':
    main()

