"""
Data Ingestion and Initial Cleaning Pipeline
Loads raw Reddit data and performs initial cleaning
"""

import json
import re
from pathlib import Path
from datetime import datetime
import pandas as pd
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DataIngestor:
    """Handles data ingestion and initial cleaning"""
    
    def __init__(self, raw_data_path='data/raw/reddit_data_latest.json'):
        """Initialize data ingestor"""
        self.raw_data_path = Path(raw_data_path)
        self.processed_dir = Path('data/processed')
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        
    def load_raw_data(self):
        """Load raw Reddit data from JSON file"""
        logger.info(f"Loading raw data from {self.raw_data_path}")
        
        with open(self.raw_data_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        logger.info(f"Loaded {len(data.get('posts', []))} posts, {len(data.get('comments', []))} comments, {len(data.get('users', {}))} users")
        return data
    
    def clean_text(self, text):
        """
        Clean text data
        
        Args:
            text: Raw text string
        
        Returns:
            Cleaned text string
        """
        if not text or text in ['[deleted]', '[removed]', None]:
            return ''
        
        # Convert to string
        text = str(text)
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s\.\,\!\?\-\:\;\'\"\_\#\@]', '', text)
        
        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text
    
    def extract_mentions(self, text):
        """
        Extract user mentions from text
        
        Args:
            text: Text to extract mentions from
        
        Returns:
            List of mentioned usernames
        """
        if not text:
            return []
        
        # Find u/username patterns
        mentions = re.findall(r'u/(\w+)', text)
        
        # Also find /u/username patterns
        mentions.extend(re.findall(r'/u/(\w+)', text))
        
        return list(set(mentions))  # Remove duplicates
    
    def extract_urls(self, text):
        """
        Extract URLs from text
        
        Args:
            text: Text to extract URLs from
        
        Returns:
            List of URLs
        """
        if not text:
            return []
        
        # Find URLs
        urls = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', text)
        
        return urls
    
    def extract_hashtags(self, text):
        """
        Extract hashtags from text
        
        Args:
            text: Text to extract hashtags from
        
        Returns:
            List of hashtags
        """
        if not text:
            return []
        
        # Find #hashtag patterns
        hashtags = re.findall(r'#(\w+)', text)
        
        return hashtags
    
    def normalize_timestamp(self, timestamp):
        """
        Normalize Unix timestamp to ISO format
        
        Args:
            timestamp: Unix timestamp
        
        Returns:
            ISO formatted datetime string
        """
        try:
            dt = datetime.fromtimestamp(float(timestamp))
            return dt.isoformat()
        except:
            return None
    
    def process_posts(self, posts):
        """
        Process and clean posts data
        
        Args:
            posts: List of raw post dictionaries
        
        Returns:
            DataFrame with processed posts
        """
        logger.info("Processing posts...")
        
        processed_posts = []
        
        for post in posts:
            # Skip deleted/removed posts
            if post['author'] in ['[deleted]', '[removed]']:
                continue
            
            # Clean and extract
            cleaned_title = self.clean_text(post['title'])
            cleaned_text = self.clean_text(post['text'])
            
            processed_post = {
                'id': post['id'],
                'title': cleaned_title,
                'text': cleaned_text,
                'title_length': len(cleaned_title),
                'text_length': len(cleaned_text),
                'author': post['author'],
                'score': post['score'],
                'upvote_ratio': post['upvote_ratio'],
                'num_comments': post['num_comments'],
                'created_utc': self.normalize_timestamp(post['created_utc']),
                'created_timestamp': post['created_utc'],
                'subreddit': post['subreddit'],
                'url': post.get('url', ''),
                'is_self': post.get('is_self', False),
                'permalink': post.get('permalink', ''),
                'awards': post.get('awards', 0),
                'mentions': self.extract_mentions(cleaned_text),
                'urls': self.extract_urls(cleaned_text),
                'hashtags': self.extract_hashtags(cleaned_text)
            }
            
            processed_posts.append(processed_post)
        
        df = pd.DataFrame(processed_posts)
        
        # Data quality checks
        df = df[df['title_length'] > 0]  # Remove posts with no title
        df = df.drop_duplicates(subset=['id'])  # Remove duplicates
        
        logger.info(f"Processed {len(df)} posts")
        return df
    
    def process_comments(self, comments):
        """
        Process and clean comments data
        
        Args:
            comments: List of raw comment dictionaries
        
        Returns:
            DataFrame with processed comments
        """
        logger.info("Processing comments...")
        
        processed_comments = []
        
        for comment in comments:
            # Skip deleted/removed comments
            if comment['author'] in ['[deleted]', '[removed]']:
                continue
            
            # Clean text
            cleaned_text = self.clean_text(comment['text'])
            
            # Skip very short comments
            if len(cleaned_text) < 3:
                continue
            
            processed_comment = {
                'id': comment['id'],
                'post_id': comment['post_id'],
                'text': cleaned_text,
                'text_length': len(cleaned_text),
                'author': comment['author'],
                'score': comment['score'],
                'created_utc': self.normalize_timestamp(comment['created_utc']),
                'created_timestamp': comment['created_utc'],
                'parent_id': comment['parent_id'],
                'is_root': comment.get('is_root', False),
                'depth': comment.get('depth', 0),
                'permalink': comment.get('permalink', ''),
                'awards': comment.get('awards', 0),
                'mentions': self.extract_mentions(cleaned_text),
                'urls': self.extract_urls(cleaned_text),
                'hashtags': self.extract_hashtags(cleaned_text)
            }
            
            processed_comments.append(processed_comment)
        
        df = pd.DataFrame(processed_comments)
        
        # Data quality checks
        df = df.drop_duplicates(subset=['id'])
        
        logger.info(f"Processed {len(df)} comments")
        return df
    
    def process_users(self, users_dict):
        """
        Process users data
        
        Args:
            users_dict: Dictionary of user data
        
        Returns:
            DataFrame with processed users
        """
        logger.info("Processing users...")
        
        processed_users = []
        
        for username, user_data in users_dict.items():
            if not user_data or username in ['[deleted]', '[removed]']:
                continue
            
            # Calculate account age in days
            created_timestamp = user_data.get('created_utc', 0)
            account_age_days = (datetime.now().timestamp() - created_timestamp) / 86400
            
            processed_user = {
                'username': username,
                'id': user_data.get('id', ''),
                'created_utc': self.normalize_timestamp(created_timestamp),
                'account_age_days': account_age_days,
                'link_karma': user_data.get('link_karma', 0),
                'comment_karma': user_data.get('comment_karma', 0),
                'total_karma': user_data.get('link_karma', 0) + user_data.get('comment_karma', 0),
                'is_employee': user_data.get('is_employee', False),
                'is_mod': user_data.get('is_mod', False),
                'is_gold': user_data.get('is_gold', False),
                'verified': user_data.get('verified', False)
            }
            
            processed_users.append(processed_user)
        
        df = pd.DataFrame(processed_users)
        df = df.drop_duplicates(subset=['username'])
        
        logger.info(f"Processed {len(df)} users")
        return df
    
    def ingest_and_clean(self):
        """
        Main ingestion pipeline
        
        Returns:
            Dictionary with processed DataFrames
        """
        # Load raw data
        raw_data = self.load_raw_data()
        
        # Process each data type
        posts_df = self.process_posts(raw_data.get('posts', []))
        comments_df = self.process_comments(raw_data.get('comments', []))
        users_df = self.process_users(raw_data.get('users', {}))
        
        # Create subreddit info
        subreddits = posts_df['subreddit'].unique()
        subreddits_df = pd.DataFrame({
            'name': subreddits,
            'total_posts': [len(posts_df[posts_df['subreddit'] == sr]) for sr in subreddits]
        })
        
        # Save processed data
        self.save_processed_data(posts_df, comments_df, users_df, subreddits_df)
        
        return {
            'posts': posts_df,
            'comments': comments_df,
            'users': users_df,
            'subreddits': subreddits_df
        }
    
    def save_processed_data(self, posts_df, comments_df, users_df, subreddits_df):
        """Save processed data to CSV files"""
        logger.info("Saving processed data...")
        
        posts_df.to_csv(self.processed_dir / 'posts.csv', index=False)
        comments_df.to_csv(self.processed_dir / 'comments.csv', index=False)
        users_df.to_csv(self.processed_dir / 'users.csv', index=False)
        subreddits_df.to_csv(self.processed_dir / 'subreddits.csv', index=False)
        
        logger.info(f"Processed data saved to {self.processed_dir}")


def main():
    """Main function"""
    ingestor = DataIngestor()
    data = ingestor.ingest_and_clean()
    
    print("\nData Ingestion Summary:")
    print(f"Posts: {len(data['posts'])}")
    print(f"Comments: {len(data['comments'])}")
    print(f"Users: {len(data['users'])}")
    print(f"Subreddits: {len(data['subreddits'])}")


if __name__ == '__main__':
    main()

