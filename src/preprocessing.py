"""
Data Preprocessing and Feature Engineering
Performs sentiment analysis, calculates metrics, and prepares data for analysis
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from datetime import datetime
import re

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DataPreprocessor:
    """Preprocesses data and engineers features"""
    
    def __init__(self, processed_data_dir='data/processed'):
        """Initialize preprocessor"""
        self.processed_dir = Path(processed_data_dir)
        self.sentiment_analyzer = SentimentIntensityAnalyzer()
        
    def load_processed_data(self):
        """Load processed data from CSV files"""
        logger.info("Loading processed data...")
        
        posts_df = pd.read_csv(self.processed_dir / 'posts.csv')
        comments_df = pd.read_csv(self.processed_dir / 'comments.csv')
        users_df = pd.read_csv(self.processed_dir / 'users.csv')
        subreddits_df = pd.read_csv(self.processed_dir / 'subreddits.csv')
        
        return {
            'posts': posts_df,
            'comments': comments_df,
            'users': users_df,
            'subreddits': subreddits_df
        }
    
    def analyze_sentiment(self, text):
        """
        Analyze sentiment of text using VADER
        
        Args:
            text: Text to analyze
        
        Returns:
            Dictionary with sentiment scores
        """
        if not text or pd.isna(text):
            return {
                'sentiment_neg': 0.0,
                'sentiment_neu': 0.0,
                'sentiment_pos': 0.0,
                'sentiment_compound': 0.0
            }
        
        scores = self.sentiment_analyzer.polarity_scores(str(text))
        
        return {
            'sentiment_neg': scores['neg'],
            'sentiment_neu': scores['neu'],
            'sentiment_pos': scores['pos'],
            'sentiment_compound': scores['compound']
        }
    
    def calculate_engagement_rate(self, score, num_comments, time_hours):
        """
        Calculate engagement rate (interactions per hour)
        
        Args:
            score: Post score
            num_comments: Number of comments
            time_hours: Hours since posting
        
        Returns:
            Engagement rate
        """
        if time_hours <= 0:
            time_hours = 0.1  # Avoid division by zero
        
        total_interactions = score + num_comments
        return total_interactions / time_hours
    
    def detect_bot_account(self, user_row):
        """
        Simple heuristic to detect potential bot accounts
        
        Args:
            user_row: User data row
        
        Returns:
            Boolean indicating if likely a bot
        """
        # Simple heuristics
        username = user_row.get('username', '').lower()
        account_age = user_row.get('account_age_days', 0)
        total_karma = user_row.get('total_karma', 0)
        
        # Bot indicators
        is_bot = False
        
        # Very young account with high karma
        if account_age < 30 and total_karma > 10000:
            is_bot = True
        
        # "bot" in username
        if 'bot' in username:
            is_bot = True
        
        # Very low karma, old account (lurker or abandoned)
        if account_age > 365 and total_karma < 10:
            is_bot = True
        
        return is_bot
    
    def extract_topics_simple(self, text, top_n=3):
        """
        Simple topic extraction using word frequency
        
        Args:
            text: Text to extract topics from
            top_n: Number of top words to return
        
        Returns:
            List of topic keywords
        """
        if not text or pd.isna(text):
            return []
        
        # Common stop words
        stop_words = set(['the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                         'of', 'is', 'it', 'this', 'that', 'with', 'as', 'by', 'from', 'be',
                         'are', 'was', 'were', 'been', 'have', 'has', 'had', 'do', 'does', 'did',
                         'will', 'would', 'should', 'could', 'may', 'might', 'can', 'i', 'you',
                         'he', 'she', 'we', 'they', 'them', 'their', 'my', 'your', 'his', 'her'])
        
        # Tokenize and count
        words = re.findall(r'\b\w+\b', str(text).lower())
        word_counts = {}
        
        for word in words:
            if len(word) > 3 and word not in stop_words:
                word_counts[word] = word_counts.get(word, 0) + 1
        
        # Get top words
        sorted_words = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)
        return [word for word, count in sorted_words[:top_n]]
    
    def preprocess_posts(self, posts_df):
        """
        Preprocess posts: add sentiment, engagement metrics, topics
        
        Args:
            posts_df: Posts DataFrame
        
        Returns:
            Enhanced posts DataFrame
        """
        logger.info("Preprocessing posts...")
        
        # Sentiment analysis
        logger.info("  Analyzing sentiment...")
        sentiment_data = posts_df.apply(
            lambda row: self.analyze_sentiment(str(row.get('title', '')) + ' ' + str(row.get('text', ''))),
            axis=1
        )
        sentiment_df = pd.DataFrame(sentiment_data.tolist())
        posts_df = pd.concat([posts_df, sentiment_df], axis=1)
        
        # Calculate time-based metrics
        logger.info("  Calculating engagement metrics...")
        current_time = datetime.now().timestamp()
        posts_df['hours_since_posted'] = (current_time - posts_df['created_timestamp']) / 3600
        posts_df['engagement_rate'] = posts_df.apply(
            lambda row: self.calculate_engagement_rate(
                row['score'],
                row['num_comments'],
                row['hours_since_posted']
            ),
            axis=1
        )
        
        # Extract topics
        logger.info("  Extracting topics...")
        posts_df['topics'] = posts_df.apply(
            lambda row: self.extract_topics_simple(str(row.get('title', '')) + ' ' + str(row.get('text', ''))),
            axis=1
        )
        
        # Engagement classification
        posts_df['engagement_level'] = pd.cut(
            posts_df['engagement_rate'],
            bins=[0, 1, 10, 100, float('inf')],
            labels=['low', 'medium', 'high', 'viral']
        )
        
        # Sentiment classification
        posts_df['sentiment_label'] = posts_df['sentiment_compound'].apply(
            lambda x: 'positive' if x > 0.05 else ('negative' if x < -0.05 else 'neutral')
        )
        
        logger.info(f"Preprocessed {len(posts_df)} posts")
        return posts_df
    
    def preprocess_comments(self, comments_df):
        """
        Preprocess comments: add sentiment and metrics
        
        Args:
            comments_df: Comments DataFrame
        
        Returns:
            Enhanced comments DataFrame
        """
        logger.info("Preprocessing comments...")
        
        # Sentiment analysis
        logger.info("  Analyzing sentiment...")
        sentiment_data = comments_df['text'].apply(self.analyze_sentiment)
        sentiment_df = pd.DataFrame(sentiment_data.tolist())
        comments_df = pd.concat([comments_df, sentiment_df], axis=1)
        
        # Calculate metrics
        logger.info("  Calculating metrics...")
        current_time = datetime.now().timestamp()
        comments_df['hours_since_posted'] = (current_time - comments_df['created_timestamp']) / 3600
        
        # Sentiment classification
        comments_df['sentiment_label'] = comments_df['sentiment_compound'].apply(
            lambda x: 'positive' if x > 0.05 else ('negative' if x < -0.05 else 'neutral')
        )
        
        # Response speed (for non-root comments)
        # This would ideally compare with parent comment time
        comments_df['is_quick_response'] = comments_df['hours_since_posted'] < 1
        
        logger.info(f"Preprocessed {len(comments_df)} comments")
        return comments_df
    
    def preprocess_users(self, users_df, posts_df, comments_df):
        """
        Preprocess users: add activity metrics and bot detection
        
        Args:
            users_df: Users DataFrame
            posts_df: Posts DataFrame
            comments_df: Comments DataFrame
        
        Returns:
            Enhanced users DataFrame
        """
        logger.info("Preprocessing users...")
        
        # Count user activity
        logger.info("  Calculating activity metrics...")
        post_counts = posts_df['author'].value_counts().to_dict()
        comment_counts = comments_df['author'].value_counts().to_dict()
        
        users_df['post_count'] = users_df['username'].map(post_counts).fillna(0).astype(int)
        users_df['comment_count'] = users_df['username'].map(comment_counts).fillna(0).astype(int)
        users_df['total_activity'] = users_df['post_count'] + users_df['comment_count']
        
        # Calculate average sentiment
        post_sentiment = posts_df.groupby('author')['sentiment_compound'].mean().to_dict()
        comment_sentiment = comments_df.groupby('author')['sentiment_compound'].mean().to_dict()
        
        users_df['avg_post_sentiment'] = users_df['username'].map(post_sentiment).fillna(0)
        users_df['avg_comment_sentiment'] = users_df['username'].map(comment_sentiment).fillna(0)
        users_df['avg_sentiment'] = (users_df['avg_post_sentiment'] + users_df['avg_comment_sentiment']) / 2
        
        # Bot detection
        logger.info("  Detecting potential bots...")
        users_df['is_likely_bot'] = users_df.apply(self.detect_bot_account, axis=1)
        
        # User classification
        users_df['user_type'] = 'lurker'
        users_df.loc[users_df['post_count'] >= 5, 'user_type'] = 'poster'
        users_df.loc[users_df['comment_count'] >= 10, 'user_type'] = 'commenter'
        users_df.loc[(users_df['post_count'] >= 5) & (users_df['comment_count'] >= 10), 'user_type'] = 'active'
        users_df.loc[users_df['total_activity'] >= 50, 'user_type'] = 'power_user'
        
        # Karma per activity
        users_df['karma_per_activity'] = users_df.apply(
            lambda row: row['total_karma'] / row['total_activity'] if row['total_activity'] > 0 else 0,
            axis=1
        )
        
        logger.info(f"Preprocessed {len(users_df)} users")
        return users_df
    
    def preprocess_subreddits(self, subreddits_df, posts_df, comments_df):
        """
        Preprocess subreddits: add aggregate metrics
        
        Args:
            subreddits_df: Subreddits DataFrame
            posts_df: Posts DataFrame
            comments_df: Comments DataFrame
        
        Returns:
            Enhanced subreddits DataFrame
        """
        logger.info("Preprocessing subreddits...")
        
        # Aggregate metrics per subreddit
        subreddit_metrics = posts_df.groupby('subreddit').agg({
            'score': ['mean', 'median', 'sum'],
            'num_comments': ['mean', 'sum'],
            'engagement_rate': 'mean',
            'sentiment_compound': 'mean'
        }).reset_index()
        
        # Flatten column names
        subreddit_metrics.columns = ['_'.join(col).strip('_') for col in subreddit_metrics.columns.values]
        subreddit_metrics.rename(columns={'subreddit': 'name'}, inplace=True)
        
        # Merge with subreddit data
        subreddits_df = subreddits_df.merge(subreddit_metrics, on='name', how='left')
        
        # Count unique users per subreddit
        unique_users = posts_df.groupby('subreddit')['author'].nunique().to_dict()
        subreddits_df['unique_users'] = subreddits_df['name'].map(unique_users).fillna(0).astype(int)
        
        # Total comments
        post_to_subreddit = posts_df.set_index('id')['subreddit'].to_dict()
        comments_df['subreddit'] = comments_df['post_id'].map(post_to_subreddit)
        total_comments = comments_df.groupby('subreddit').size().to_dict()
        subreddits_df['total_comments'] = subreddits_df['name'].map(total_comments).fillna(0).astype(int)
        
        logger.info(f"Preprocessed {len(subreddits_df)} subreddits")
        return subreddits_df
    
    def preprocess_all(self):
        """
        Main preprocessing pipeline
        
        Returns:
            Dictionary with preprocessed DataFrames
        """
        # Load data
        data = self.load_processed_data()
        
        # Preprocess each type
        posts_df = self.preprocess_posts(data['posts'])
        comments_df = self.preprocess_comments(data['comments'])
        users_df = self.preprocess_users(data['users'], posts_df, comments_df)
        subreddits_df = self.preprocess_subreddits(data['subreddits'], posts_df, comments_df)
        
        # Save preprocessed data
        self.save_preprocessed_data(posts_df, comments_df, users_df, subreddits_df)
        
        return {
            'posts': posts_df,
            'comments': comments_df,
            'users': users_df,
            'subreddits': subreddits_df
        }
    
    def save_preprocessed_data(self, posts_df, comments_df, users_df, subreddits_df):
        """Save preprocessed data to CSV files"""
        logger.info("Saving preprocessed data...")
        
        posts_df.to_csv(self.processed_dir / 'posts_preprocessed.csv', index=False)
        comments_df.to_csv(self.processed_dir / 'comments_preprocessed.csv', index=False)
        users_df.to_csv(self.processed_dir / 'users_preprocessed.csv', index=False)
        subreddits_df.to_csv(self.processed_dir / 'subreddits_preprocessed.csv', index=False)
        
        logger.info("Preprocessing complete!")


def main():
    """Main function"""
    preprocessor = DataPreprocessor()
    data = preprocessor.preprocess_all()
    
    print("\nPreprocessing Summary:")
    print(f"Posts: {len(data['posts'])} (with sentiment and engagement metrics)")
    print(f"Comments: {len(data['comments'])} (with sentiment)")
    print(f"Users: {len(data['users'])} (with activity metrics and bot detection)")
    print(f"Subreddits: {len(data['subreddits'])} (with aggregate metrics)")
    
    print("\nSentiment Distribution:")
    print(data['posts']['sentiment_label'].value_counts())
    
    print("\nUser Types:")
    print(data['users']['user_type'].value_counts())


if __name__ == '__main__':
    main()

