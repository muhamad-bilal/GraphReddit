"""
Real-time Reddit Data Collection using PRAW
Streams posts and comments from specified subreddits
"""

import praw
import json
import time
from datetime import datetime, timedelta
from pathlib import Path
import yaml
from tqdm import tqdm
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class RedditCollector:
    """Collects real-time data from Reddit using PRAW"""
    
    def __init__(self, config_path='config/config.yaml'):
        """Initialize Reddit API connection"""
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.reddit = praw.Reddit(
            client_id=self.config['reddit']['client_id'],
            client_secret=self.config['reddit']['client_secret'],
            user_agent=self.config['reddit']['user_agent']
        )
        
        self.subreddits = self.config['subreddits']
        self.output_dir = Path('data/raw')
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Reddit collector initialized for subreddits: {self.subreddits}")
    
    def collect_posts(self, subreddit_name, limit=1000, time_filter='day'):
        """
        Collect posts from a subreddit
        
        Args:
            subreddit_name: Name of subreddit
            limit: Maximum number of posts to collect
            time_filter: Time filter (hour, day, week, month, year, all)
        
        Returns:
            List of post dictionaries
        """
        subreddit = self.reddit.subreddit(subreddit_name)
        posts = []
        
        logger.info(f"Collecting posts from r/{subreddit_name}...")
        
        try:
            # Collect from multiple sources for diversity
            sources = [
                ('hot', subreddit.hot(limit=limit//3)),
                ('new', subreddit.new(limit=limit//3)),
                ('top', subreddit.top(time_filter=time_filter, limit=limit//3))
            ]
            
            for source_name, source in sources:
                logger.info(f"  Fetching {source_name} posts...")
                for post in tqdm(source, desc=f"{source_name.capitalize()} posts"):
                    post_data = {
                        'id': post.id,
                        'title': post.title,
                        'text': post.selftext,
                        'author': str(post.author) if post.author else '[deleted]',
                        'score': post.score,
                        'upvote_ratio': post.upvote_ratio,
                        'num_comments': post.num_comments,
                        'created_utc': post.created_utc,
                        'subreddit': subreddit_name,
                        'url': post.url,
                        'is_self': post.is_self,
                        'link_flair_text': post.link_flair_text,
                        'permalink': post.permalink,
                        'awards': post.total_awards_received,
                        'collection_time': datetime.now().isoformat()
                    }
                    posts.append(post_data)
            
            logger.info(f"Collected {len(posts)} posts from r/{subreddit_name}")
            return posts
            
        except Exception as e:
            logger.error(f"Error collecting posts from r/{subreddit_name}: {e}")
            return posts
    
    def collect_comments(self, post_id, limit=100):
        """
        Collect comments from a specific post
        
        Args:
            post_id: Reddit post ID
            limit: Maximum number of comments to collect
        
        Returns:
            List of comment dictionaries
        """
        try:
            submission = self.reddit.submission(id=post_id)
            submission.comments.replace_more(limit=0)  # Remove MoreComments objects
            
            comments = []
            comment_queue = list(submission.comments)
            
            while comment_queue and len(comments) < limit:
                comment = comment_queue.pop(0)
                
                comment_data = {
                    'id': comment.id,
                    'post_id': post_id,
                    'text': comment.body,
                    'author': str(comment.author) if comment.author else '[deleted]',
                    'score': comment.score,
                    'created_utc': comment.created_utc,
                    'parent_id': comment.parent_id,
                    'is_root': comment.parent_id == f"t3_{post_id}",
                    'depth': comment.depth,
                    'permalink': comment.permalink,
                    'awards': comment.total_awards_received,
                    'collection_time': datetime.now().isoformat()
                }
                comments.append(comment_data)
                
                # Add replies to queue
                comment_queue.extend(comment.replies)
            
            return comments
            
        except Exception as e:
            logger.error(f"Error collecting comments for post {post_id}: {e}")
            return []
    
    def collect_user_info(self, username):
        """
        Collect user information
        
        Args:
            username: Reddit username
        
        Returns:
            User info dictionary
        """
        try:
            if username in ['[deleted]', '[removed]', None]:
                return None
            
            user = self.reddit.redditor(username)
            
            user_data = {
                'username': username,
                'id': user.id,
                'created_utc': user.created_utc,
                'link_karma': user.link_karma,
                'comment_karma': user.comment_karma,
                'is_employee': user.is_employee,
                'is_mod': user.is_mod,
                'is_gold': user.is_gold,
                'verified': user.verified,
                'collection_time': datetime.now().isoformat()
            }
            return user_data
            
        except Exception as e:
            logger.debug(f"Could not fetch user info for {username}: {e}")
            return None
    
    def stream_subreddit_data(self, duration_hours=24):
        """
        Stream data from subreddits over a period of time
        
        Args:
            duration_hours: How long to collect data (in hours)
        """
        end_time = datetime.now() + timedelta(hours=duration_hours)
        check_interval = self.config['collection']['check_interval_seconds']
        
        logger.info(f"Starting data collection for {duration_hours} hours")
        logger.info(f"Will check for new posts every {check_interval} seconds")
        
        all_data = {
            'posts': [],
            'comments': [],
            'users': {},
            'metadata': {
                'start_time': datetime.now().isoformat(),
                'subreddits': self.subreddits,
                'duration_hours': duration_hours
            }
        }
        
        while datetime.now() < end_time:
            for subreddit_name in self.subreddits:
                # Collect recent posts
                posts = self.collect_posts(subreddit_name, limit=100, time_filter='hour')
                
                for post in posts:
                    # Check if post is new (not already collected)
                    if not any(p['id'] == post['id'] for p in all_data['posts']):
                        all_data['posts'].append(post)
                        
                        # Collect comments for this post
                        comments = self.collect_comments(post['id'], limit=50)
                        all_data['comments'].extend(comments)
                        
                        # Collect user info
                        for user in [post['author']] + [c['author'] for c in comments]:
                            if user not in all_data['users'] and user not in ['[deleted]', '[removed]']:
                                user_info = self.collect_user_info(user)
                                if user_info:
                                    all_data['users'][user] = user_info
            
            # Save checkpoint
            self.save_data(all_data, checkpoint=True)
            
            # Wait before next check
            remaining = (end_time - datetime.now()).total_seconds()
            if remaining > 0:
                wait_time = min(check_interval, remaining)
                logger.info(f"Waiting {wait_time} seconds before next check...")
                logger.info(f"Current stats: {len(all_data['posts'])} posts, {len(all_data['comments'])} comments, {len(all_data['users'])} users")
                time.sleep(wait_time)
        
        # Final save
        all_data['metadata']['end_time'] = datetime.now().isoformat()
        self.save_data(all_data, checkpoint=False)
        
        logger.info("Data collection completed!")
        logger.info(f"Total: {len(all_data['posts'])} posts, {len(all_data['comments'])} comments, {len(all_data['users'])} users")
        
        return all_data
    
    def collect_batch_data(self):
        """
        Collect a batch of data from all configured subreddits
        (Alternative to streaming for faster data collection)
        """
        logger.info("Starting batch data collection...")
        
        all_data = {
            'posts': [],
            'comments': [],
            'users': {},
            'metadata': {
                'collection_time': datetime.now().isoformat(),
                'subreddits': self.subreddits,
                'mode': 'batch'
            }
        }
        
        for subreddit_name in self.subreddits:
            # Collect posts
            posts = self.collect_posts(
                subreddit_name,
                limit=self.config['collection']['post_limit'],
                time_filter='week'
            )
            all_data['posts'].extend(posts)
            
            # Collect comments for each post
            logger.info(f"Collecting comments for {len(posts)} posts from r/{subreddit_name}...")
            for post in tqdm(posts, desc="Processing posts"):
                comments = self.collect_comments(
                    post['id'],
                    limit=self.config['collection']['comment_limit_per_post']
                )
                all_data['comments'].extend(comments)
                
                # Small delay to respect API limits
                time.sleep(0.1)
            
            # Collect user information
            logger.info("Collecting user information...")
            unique_users = set()
            unique_users.add(post['author'] for post in posts)
            unique_users.update(c['author'] for c in all_data['comments'])
            
            for username in tqdm(unique_users, desc="Fetching user data"):
                if username not in ['[deleted]', '[removed]', None]:
                    user_info = self.collect_user_info(username)
                    if user_info:
                        all_data['users'][username] = user_info
                    time.sleep(0.1)
        
        # Save data
        self.save_data(all_data)
        
        logger.info("Batch collection completed!")
        logger.info(f"Total: {len(all_data['posts'])} posts, {len(all_data['comments'])} comments, {len(all_data['users'])} users")
        
        return all_data
    
    def save_data(self, data, checkpoint=False):
        """Save collected data to JSON files"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if checkpoint:
            filename = f'reddit_data_checkpoint_{timestamp}.json'
        else:
            filename = f'reddit_data_{timestamp}.json'
        
        filepath = self.output_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Data saved to {filepath}")
        
        # Also save latest version
        latest_path = self.output_dir / 'reddit_data_latest.json'
        with open(latest_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)


def main():
    """Main function to run data collection"""
    collector = RedditCollector()
    
    # Use batch collection for faster results
    # For real streaming, use: collector.stream_subreddit_data(duration_hours=24)
    collector.collect_batch_data()


if __name__ == '__main__':
    main()

