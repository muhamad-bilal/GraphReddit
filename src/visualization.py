"""
Visualization Module
Creates network graphs and statistical visualizations of query results
"""

import pandas as pd
import numpy as np
import networkx as nx
from pyvis.network import Network
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import logging
from neo4j import GraphDatabase
import yaml
import json

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

sns.set_style("whitegrid")


class GraphVisualizer:
    """Creates visualizations for graph data and query results"""
    
    def __init__(self, config_path='config/config.yaml'):
        """Initialize visualizer"""
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        self.driver = GraphDatabase.driver(
            config['neo4j']['uri'],
            auth=(config['neo4j']['user'], config['neo4j']['password'])
        )
        
        self.figures_dir = Path('outputs/figures')
        self.results_dir = Path('outputs/results')
        self.figures_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Graph visualizer initialized")
    
    def close(self):
        """Close Neo4j connection"""
        self.driver.close()
    
    def create_user_network_graph(self, limit=50):
        """
        Create interactive network graph of users and their interactions
        
        Args:
            limit: Number of top users to include
        """
        logger.info("Creating user interaction network graph...")
        
        # Get user interaction data
        query = """
        MATCH (u1:User)-[:COMMENTED]->(c1:Comment)-[:REPLIES_TO]->(c2:Comment)<-[:COMMENTED]-(u2:User)
        WHERE u1.username <> u2.username
        WITH u1, u2, count(*) as interactions
        WHERE interactions > 1
        MATCH (u1)
        MATCH (u2)
        RETURN u1.username as user1,
               u2.username as user2,
               interactions,
               u1.total_activity as user1_activity,
               u2.total_activity as user2_activity
        ORDER BY interactions DESC
        LIMIT $limit
        """
        
        with self.driver.session() as session:
            result = session.run(query, limit=limit)
            interactions = [dict(record) for record in result]
        
        # Create network
        net = Network(height='800px', width='100%', bgcolor='#222222', font_color='white')
        net.barnes_hut(gravity=-80000, central_gravity=0.3, spring_length=250)
        
        # Add nodes and edges
        users = set()
        for interaction in interactions:
            user1 = interaction['user1']
            user2 = interaction['user2']
            weight = interaction['interactions']
            
            # Add nodes
            if user1 not in users:
                size = min(50, 10 + interaction['user1_activity'] / 10)
                net.add_node(user1, label=user1, size=size, color='#4CAF50', title=f"Activity: {interaction['user1_activity']}")
                users.add(user1)
            
            if user2 not in users:
                size = min(50, 10 + interaction['user2_activity'] / 10)
                net.add_node(user2, label=user2, size=size, color='#2196F3', title=f"Activity: {interaction['user2_activity']}")
                users.add(user2)
            
            # Add edge
            net.add_edge(user1, user2, value=weight, title=f"{weight} interactions")
        
        # Save
        output_path = str(self.figures_dir / 'network_user_interactions.html')
        net.save_graph(output_path)
        logger.info(f"User network graph saved to {output_path}")
    
    def create_subreddit_network_graph(self):
        """
        Create network graph showing subreddits and cross-posting users
        """
        logger.info("Creating subreddit network graph...")
        
        # Get cross-subreddit user data
        query = """
        MATCH (s1:Subreddit)<-[:ACTIVE_IN]-(u:User)-[:ACTIVE_IN]->(s2:Subreddit)
        WHERE s1.name < s2.name
        WITH s1, s2, count(DISTINCT u) as shared_users
        WHERE shared_users > 1
        RETURN s1.name as subreddit1,
               s2.name as subreddit2,
               shared_users
        ORDER BY shared_users DESC
        """
        
        with self.driver.session() as session:
            result = session.run(query)
            connections = [dict(record) for record in result]
        
        if not connections:
            logger.warning("No cross-subreddit connections found")
            return
        
        # Create network
        net = Network(height='800px', width='100%', bgcolor='#ffffff', font_color='black')
        net.barnes_hut()
        
        # Add nodes and edges
        subreddits = set()
        for conn in connections:
            sub1 = conn['subreddit1']
            sub2 = conn['subreddit2']
            weight = conn['shared_users']
            
            # Add nodes
            if sub1 not in subreddits:
                net.add_node(sub1, label=f"r/{sub1}", size=30, color='#FF5722')
                subreddits.add(sub1)
            
            if sub2 not in subreddits:
                net.add_node(sub2, label=f"r/{sub2}", size=30, color='#FF9800')
                subreddits.add(sub2)
            
            # Add edge
            net.add_edge(sub1, sub2, value=weight, title=f"{weight} shared users")
        
        # Save
        output_path = str(self.figures_dir / 'network_subreddit_connections.html')
        net.save_graph(output_path)
        logger.info(f"Subreddit network graph saved to {output_path}")
    
    def create_comment_thread_tree(self, post_id):
        """
        Create tree visualization of comment thread
        
        Args:
            post_id: ID of post to visualize
        """
        logger.info(f"Creating comment thread tree for post {post_id}...")
        
        # Get comment thread data
        query = """
        MATCH (p:Post {id: $post_id})
        OPTIONAL MATCH (c:Comment)-[:REPLIES_TO*]->(p)
        OPTIONAL MATCH (u:User)-[:COMMENTED]->(c)
        RETURN p.title as post_title,
               c.id as comment_id,
               u.username as author,
               c.score as score,
               c.depth as depth,
               c.sentiment_label as sentiment
        ORDER BY c.depth
        """
        
        with self.driver.session() as session:
            result = session.run(query, post_id=post_id)
            data = [dict(record) for record in result]
        
        if len(data) == 0:
            logger.warning(f"No comment thread found for post {post_id}")
            return
        
        # Create network
        net = Network(height='900px', width='100%', directed=True, bgcolor='#f5f5f5')
        net.set_options("""
        var options = {
          "layout": {
            "hierarchical": {
              "enabled": true,
              "direction": "UD"
            }
          }
        }
        """)
        
        # Add post node
        post_title = data[0]['post_title'] if data[0]['post_title'] else 'Post'
        net.add_node('post', label='POST', size=40, color='#E91E63', title=post_title)
        
        # Add comment nodes
        for item in data:
            if item['comment_id']:
                comment_id = item['comment_id']
                author = item['author'] or 'Unknown'
                score = item['score'] or 0
                depth = item['depth'] or 0
                sentiment = item['sentiment'] or 'neutral'
                
                # Color by sentiment
                color = '#4CAF50' if sentiment == 'positive' else ('#F44336' if sentiment == 'negative' else '#9E9E9E')
                
                net.add_node(comment_id, 
                           label=f"{author}\n(+{score})",
                           size=max(15, min(30, 15 + score/2)),
                           color=color,
                           level=depth,
                           title=f"Author: {author}\\nScore: {score}\\nSentiment: {sentiment}")
                
                net.add_edge('post', comment_id)
        
        # Save
        output_path = str(self.figures_dir / f'thread_tree_{post_id}.html')
        net.save_graph(output_path)
        logger.info(f"Comment thread tree saved to {output_path}")
    
    def visualize_influence_map(self):
        """
        Create heatmap of user influence scores
        """
        logger.info("Creating user influence heatmap...")
        
        # Load influence data
        influence_file = self.results_dir / 'complex_query_1_user_influence.csv'
        if not influence_file.exists():
            logger.warning("Influence data not found. Run complex queries first.")
            return
        
        df = pd.read_csv(influence_file)
        
        # Create figure
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # 1. Top users bar chart
        top_users = df.head(15)
        axes[0, 0].barh(range(len(top_users)), top_users['influence_score'].values, color='steelblue')
        axes[0, 0].set_yticks(range(len(top_users)))
        axes[0, 0].set_yticklabels(top_users['username'].values)
        axes[0, 0].set_xlabel('Influence Score')
        axes[0, 0].set_title('Top 15 Most Influential Users')
        axes[0, 0].invert_yaxis()
        
        # 2. Karma vs Influence scatter
        axes[0, 1].scatter(df['karma'], df['influence_score'], alpha=0.6, c='coral', s=100)
        axes[0, 1].set_xlabel('Total Karma')
        axes[0, 1].set_ylabel('Influence Score')
        axes[0, 1].set_title('Karma vs Influence')
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Posts vs Comments contribution
        axes[1, 0].scatter(df['posts'], df['comments'], s=df['influence_score']/10, alpha=0.5, c='green')
        axes[1, 0].set_xlabel('Number of Posts')
        axes[1, 0].set_ylabel('Number of Comments')
        axes[1, 0].set_title('Activity Distribution (size = influence)')
        axes[1, 0].grid(True, alpha=0.3)
        
        # 4. Mentioned by others
        axes[1, 1].bar(range(min(15, len(top_users))), top_users['mentioned_by'].values[:15], color='purple', alpha=0.7)
        axes[1, 1].set_xticks(range(min(15, len(top_users))))
        axes[1, 1].set_xticklabels(top_users['username'].values[:15], rotation=45, ha='right')
        axes[1, 1].set_ylabel('Times Mentioned')
        axes[1, 1].set_title('User Mentions (Influence Indicator)')
        
        plt.tight_layout()
        plt.savefig(self.figures_dir / 'influence_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("Influence heatmap created")
    
    def visualize_sentiment_flow(self):
        """
        Visualize sentiment propagation patterns
        """
        logger.info("Creating sentiment flow visualization...")
        
        # Load sentiment propagation data
        sentiment_file = self.results_dir / 'complex_query_4_sentiment_propagation.csv'
        if not sentiment_file.exists():
            logger.warning("Sentiment data not found. Run complex queries first.")
            return
        
        df = pd.read_csv(sentiment_file)
        
        # Create figure
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # 1. Sentiment divergence
        axes[0, 0].barh(range(min(15, len(df))), df['sentiment_divergence'].values[:15], color='red', alpha=0.7)
        axes[0, 0].set_yticks(range(min(15, len(df))))
        axes[0, 0].set_yticklabels([title[:50] + '...' if len(title) > 50 else title 
                                    for title in df['post_title'].values[:15]], fontsize=8)
        axes[0, 0].set_xlabel('Sentiment Divergence')
        axes[0, 0].set_title('Posts with Highest Sentiment Shift in Comments')
        axes[0, 0].invert_yaxis()
        
        # 2. Post vs Comment sentiment scatter
        axes[0, 1].scatter(df['post_sentiment'], df['avg_comment_sentiment'], 
                          alpha=0.6, c=df['sentiment_divergence'], cmap='Reds', s=100)
        axes[0, 1].plot([-1, 1], [-1, 1], 'k--', alpha=0.3)
        axes[0, 1].set_xlabel('Post Sentiment')
        axes[0, 1].set_ylabel('Average Comment Sentiment')
        axes[0, 1].set_title('Sentiment Agreement (diagonal = agreement)')
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Sentiment by depth
        axes[1, 0].scatter(df['max_depth'], df['avg_comment_sentiment'], alpha=0.6, c='green', s=100)
        axes[1, 0].axhline(y=0, color='red', linestyle='--', alpha=0.5)
        axes[1, 0].set_xlabel('Max Thread Depth')
        axes[1, 0].set_ylabel('Average Sentiment')
        axes[1, 0].set_title('Sentiment vs Discussion Depth')
        axes[1, 0].grid(True, alpha=0.3)
        
        # 4. Total comments vs divergence
        axes[1, 1].scatter(df['total_comments'], df['sentiment_divergence'], alpha=0.6, c='purple', s=100)
        axes[1, 1].set_xlabel('Total Comments')
        axes[1, 1].set_ylabel('Sentiment Divergence')
        axes[1, 1].set_title('Discussion Size vs Sentiment Shift')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(self.figures_dir / 'sentiment_flow_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("Sentiment flow visualization created")
    
    def visualize_viral_cascades(self):
        """
        Visualize viral post patterns
        """
        logger.info("Creating viral cascade visualization...")
        
        # Load viral posts data
        viral_file = self.results_dir / 'complex_query_5_viral_posts.csv'
        if not viral_file.exists():
            logger.warning("Viral posts data not found. Run complex queries first.")
            return
        
        try:
            df = pd.read_csv(viral_file)
            if len(df) == 0:
                logger.warning("No viral posts found. Skipping viral cascade visualization.")
                return
        except pd.errors.EmptyDataError:
            logger.warning("No viral posts data available. Skipping viral cascade visualization.")
            return
        
        # Create figure
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # 1. Top viral posts
        top_viral = df.head(10)
        axes[0, 0].barh(range(len(top_viral)), top_viral['total_comments_in_thread'].values, color='orange')
        axes[0, 0].set_yticks(range(len(top_viral)))
        axes[0, 0].set_yticklabels([title[:40] + '...' if len(title) > 40 else title 
                                    for title in top_viral['title'].values], fontsize=8)
        axes[0, 0].set_xlabel('Total Comments in Thread')
        axes[0, 0].set_title('Top 10 Viral Posts')
        axes[0, 0].invert_yaxis()
        
        # 2. Score vs Comments
        axes[0, 1].scatter(df['score'], df['total_comments_in_thread'], 
                          alpha=0.6, s=df['engagement_rate']*10, c='red')
        axes[0, 1].set_xlabel('Post Score')
        axes[0, 1].set_ylabel('Total Comments')
        axes[0, 1].set_title('Virality Pattern (size = engagement rate)')
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Direct vs Total comments
        axes[1, 0].scatter(df['direct_comments'], df['total_comments_in_thread'], alpha=0.6, c='green', s=100)
        axes[1, 0].plot([0, df['direct_comments'].max()], [0, df['direct_comments'].max()], 'k--', alpha=0.3)
        axes[1, 0].set_xlabel('Direct Comments')
        axes[1, 0].set_ylabel('Total Comments in Thread')
        axes[1, 0].set_title('Comment Cascade Effect')
        axes[1, 0].grid(True, alpha=0.3)
        
        # 4. Viral posts by subreddit
        if 'subreddit' in df.columns:
            subreddit_counts = df['subreddit'].value_counts()
            axes[1, 1].bar(range(len(subreddit_counts)), subreddit_counts.values, color='steelblue', alpha=0.7)
            axes[1, 1].set_xticks(range(len(subreddit_counts)))
            axes[1, 1].set_xticklabels(subreddit_counts.index, rotation=45)
            axes[1, 1].set_ylabel('Number of Viral Posts')
            axes[1, 1].set_title('Viral Posts by Subreddit')
        
        plt.tight_layout()
        plt.savefig(self.figures_dir / 'viral_cascades_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("Viral cascade visualization created")
    
    def visualize_community_structure(self):
        """
        Visualize community clusters
        """
        logger.info("Creating community structure visualization...")
        
        # Load community data
        community_file = self.results_dir / 'complex_query_8_community_clusters.csv'
        if not community_file.exists():
            logger.warning("Community data not found. Run complex queries first.")
            return
        
        df = pd.read_csv(community_file)
        
        # Create figure
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # 1. Community size
        axes[0, 0].bar(range(min(10, len(df))), df['user_count'].values[:10], color='teal', alpha=0.7)
        axes[0, 0].set_xticks(range(min(10, len(df))))
        axes[0, 0].set_xticklabels([f"r/{name}" for name in df['subreddit'].values[:10]], rotation=45, ha='right')
        axes[0, 0].set_ylabel('Number of Users')
        axes[0, 0].set_title('Community Size by Subreddit')
        
        # 2. Engagement distribution
        axes[0, 1].scatter(df['user_count'], df['avg_engagement'], alpha=0.6, c='coral', s=100)
        axes[0, 1].set_xlabel('User Count')
        axes[0, 1].set_ylabel('Average Engagement Rate')
        axes[0, 1].set_title('Community Size vs Engagement')
        axes[0, 1].set_yscale('log')
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Sentiment by community
        axes[1, 0].barh(range(min(10, len(df))), df['avg_sentiment'].values[:10],
                       color=['green' if x > 0 else 'red' for x in df['avg_sentiment'].values[:10]],
                       alpha=0.7)
        axes[1, 0].set_yticks(range(min(10, len(df))))
        axes[1, 0].set_yticklabels([f"r/{name}" for name in df['subreddit'].values[:10]])
        axes[1, 0].set_xlabel('Average Sentiment')
        axes[1, 0].set_title('Community Sentiment')
        axes[1, 0].axvline(x=0, color='black', linestyle='--', alpha=0.5)
        axes[1, 0].invert_yaxis()
        
        # 4. Users per post ratio
        axes[1, 1].scatter(df['total_posts'], df['users_per_post_ratio'], alpha=0.6, c='purple', s=100)
        axes[1, 1].set_xlabel('Total Posts')
        axes[1, 1].set_ylabel('Users per Post Ratio')
        axes[1, 1].set_title('Community Participation Pattern')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(self.figures_dir / 'community_structure_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("Community structure visualization created")
    
    def create_all_visualizations(self):
        """
        Create all visualizations
        """
        logger.info("Creating all visualizations...")
        
        # Network graphs
        self.create_user_network_graph(limit=50)
        self.create_subreddit_network_graph()
        
        # Get a sample post for thread tree
        query = "MATCH (p:Post) WHERE p.num_comments > 5 RETURN p.id as post_id LIMIT 1"
        with self.driver.session() as session:
            result = session.run(query).data()
            if result:
                self.create_comment_thread_tree(result[0]['post_id'])
        
        # Statistical visualizations
        self.visualize_influence_map()
        self.visualize_sentiment_flow()
        self.visualize_viral_cascades()
        self.visualize_community_structure()
        
        logger.info("All visualizations created successfully!")
        logger.info(f"Check {self.figures_dir} for all outputs")


def main():
    """Main function"""
    visualizer = GraphVisualizer()
    
    try:
        visualizer.create_all_visualizations()
        print("\n" + "="*60)
        print("VISUALIZATIONS COMPLETE")
        print("="*60)
        print(f"\nAll visualizations saved to: {visualizer.figures_dir}")
        print("\nGenerated files:")
        print("  - network_user_interactions.html (interactive)")
        print("  - network_subreddit_connections.html (interactive)")
        print("  - thread_tree_*.html (interactive)")
        print("  - influence_analysis.png")
        print("  - sentiment_flow_analysis.png")
        print("  - viral_cascades_analysis.png")
        print("  - community_structure_analysis.png")
        
    finally:
        visualizer.close()


if __name__ == '__main__':
    main()

