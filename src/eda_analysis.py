"""
Exploratory Data Analysis (EDA)
Statistical analysis and visualizations of Reddit data
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from datetime import datetime
import logging
from scipy import stats
from wordcloud import WordCloud
import json

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Set plot style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 8)


class EDAAnalyzer:
    """Performs exploratory data analysis"""
    
    def __init__(self, processed_data_dir='data/processed'):
        """Initialize EDA analyzer"""
        self.processed_dir = Path(processed_data_dir)
        self.output_dir = Path('outputs/figures')
        self.results_dir = Path('outputs/results')
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        
    def load_preprocessed_data(self):
        """Load preprocessed data"""
        logger.info("Loading preprocessed data...")
        
        posts_df = pd.read_csv(self.processed_dir / 'posts_preprocessed.csv')
        comments_df = pd.read_csv(self.processed_dir / 'comments_preprocessed.csv')
        users_df = pd.read_csv(self.processed_dir / 'users_preprocessed.csv')
        subreddits_df = pd.read_csv(self.processed_dir / 'subreddits_preprocessed.csv')
        
        # Convert timestamps
        posts_df['created_utc'] = pd.to_datetime(posts_df['created_utc'])
        comments_df['created_utc'] = pd.to_datetime(comments_df['created_utc'])
        users_df['created_utc'] = pd.to_datetime(users_df['created_utc'])
        
        return {
            'posts': posts_df,
            'comments': comments_df,
            'users': users_df,
            'subreddits': subreddits_df
        }
    
    def time_series_analysis(self, posts_df, comments_df):
        """
        Analyze posting patterns over time
        
        Args:
            posts_df: Posts DataFrame
            comments_df: Comments DataFrame
        """
        logger.info("Performing time series analysis...")
        
        # Posts over time
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # 1. Posts over time
        posts_df.set_index('created_utc').resample('H')['id'].count().plot(
            ax=axes[0, 0], title='Posts Over Time (Hourly)', color='steelblue'
        )
        axes[0, 0].set_xlabel('Time')
        axes[0, 0].set_ylabel('Number of Posts')
        axes[0, 0].grid(True, alpha=0.3)
        
        # 2. Comments over time
        comments_df.set_index('created_utc').resample('H')['id'].count().plot(
            ax=axes[0, 1], title='Comments Over Time (Hourly)', color='coral'
        )
        axes[0, 1].set_xlabel('Time')
        axes[0, 1].set_ylabel('Number of Comments')
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Activity by hour of day
        posts_df['hour'] = posts_df['created_utc'].dt.hour
        posts_hourly = posts_df.groupby('hour').size()
        axes[1, 0].bar(posts_hourly.index, posts_hourly.values, color='steelblue', alpha=0.7)
        axes[1, 0].set_title('Posts by Hour of Day')
        axes[1, 0].set_xlabel('Hour')
        axes[1, 0].set_ylabel('Number of Posts')
        axes[1, 0].grid(True, alpha=0.3)
        
        # 4. Activity by day of week
        posts_df['day_of_week'] = posts_df['created_utc'].dt.day_name()
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        posts_daily = posts_df.groupby('day_of_week').size().reindex(day_order)
        axes[1, 1].bar(range(7), posts_daily.values, color='steelblue', alpha=0.7)
        axes[1, 1].set_title('Posts by Day of Week')
        axes[1, 1].set_xticks(range(7))
        axes[1, 1].set_xticklabels(['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'])
        axes[1, 1].set_ylabel('Number of Posts')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(self.output_dir / 'time_series_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("Time series analysis complete")
    
    def distribution_analysis(self, posts_df, comments_df):
        """
        Analyze distributions of key metrics
        
        Args:
            posts_df: Posts DataFrame
            comments_df: Comments DataFrame
        """
        logger.info("Performing distribution analysis...")
        
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        
        # 1. Post score distribution
        axes[0, 0].hist(posts_df['score'], bins=50, color='steelblue', alpha=0.7, edgecolor='black')
        axes[0, 0].set_title('Distribution of Post Scores')
        axes[0, 0].set_xlabel('Score')
        axes[0, 0].set_ylabel('Frequency')
        axes[0, 0].set_yscale('log')
        
        # 2. Number of comments distribution
        axes[0, 1].hist(posts_df['num_comments'], bins=50, color='coral', alpha=0.7, edgecolor='black')
        axes[0, 1].set_title('Distribution of Comment Counts')
        axes[0, 1].set_xlabel('Number of Comments')
        axes[0, 1].set_ylabel('Frequency')
        axes[0, 1].set_yscale('log')
        
        # 3. Post length distribution
        axes[0, 2].hist(posts_df['text_length'], bins=50, color='green', alpha=0.7, edgecolor='black')
        axes[0, 2].set_title('Distribution of Post Lengths')
        axes[0, 2].set_xlabel('Text Length (characters)')
        axes[0, 2].set_ylabel('Frequency')
        
        # 4. Upvote ratio distribution
        axes[1, 0].hist(posts_df['upvote_ratio'], bins=50, color='purple', alpha=0.7, edgecolor='black')
        axes[1, 0].set_title('Distribution of Upvote Ratios')
        axes[1, 0].set_xlabel('Upvote Ratio')
        axes[1, 0].set_ylabel('Frequency')
        
        # 5. Comment depth distribution
        axes[1, 1].hist(comments_df['depth'], bins=range(0, comments_df['depth'].max() + 1), 
                       color='orange', alpha=0.7, edgecolor='black')
        axes[1, 1].set_title('Distribution of Comment Depths')
        axes[1, 1].set_xlabel('Comment Depth')
        axes[1, 1].set_ylabel('Frequency')
        
        # 6. Engagement rate distribution (log scale)
        axes[1, 2].hist(posts_df['engagement_rate'], bins=50, color='red', alpha=0.7, edgecolor='black')
        axes[1, 2].set_title('Distribution of Engagement Rates')
        axes[1, 2].set_xlabel('Engagement Rate')
        axes[1, 2].set_ylabel('Frequency')
        axes[1, 2].set_xscale('log')
        
        plt.tight_layout()
        plt.savefig(self.output_dir / 'distribution_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("Distribution analysis complete")
    
    def correlation_analysis(self, posts_df):
        """
        Analyze correlations between variables
        
        Args:
            posts_df: Posts DataFrame
        """
        logger.info("Performing correlation analysis...")
        
        # Select numeric columns for correlation
        numeric_cols = ['score', 'upvote_ratio', 'num_comments', 'text_length', 
                       'sentiment_compound', 'engagement_rate', 'awards']
        
        correlation_matrix = posts_df[numeric_cols].corr()
        
        # Create heatmap
        plt.figure(figsize=(12, 10))
        sns.heatmap(correlation_matrix, annot=True, cmap='coolwarm', center=0,
                   square=True, linewidths=1, cbar_kws={"shrink": 0.8})
        plt.title('Correlation Matrix of Post Metrics', fontsize=16, fontweight='bold')
        plt.tight_layout()
        plt.savefig(self.output_dir / 'correlation_matrix.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        # Scatter plots for key relationships
        fig, axes = plt.subplots(2, 2, figsize=(14, 12))
        
        # 1. Sentiment vs Score
        axes[0, 0].scatter(posts_df['sentiment_compound'], posts_df['score'], 
                          alpha=0.5, c='steelblue', s=30)
        axes[0, 0].set_xlabel('Sentiment (compound)')
        axes[0, 0].set_ylabel('Score')
        axes[0, 0].set_title('Sentiment vs Score')
        axes[0, 0].grid(True, alpha=0.3)
        
        # 2. Text length vs Comments
        axes[0, 1].scatter(posts_df['text_length'], posts_df['num_comments'], 
                          alpha=0.5, c='coral', s=30)
        axes[0, 1].set_xlabel('Text Length')
        axes[0, 1].set_ylabel('Number of Comments')
        axes[0, 1].set_title('Text Length vs Comments')
        axes[0, 1].grid(True, alpha=0.3)
        
        # 3. Upvote ratio vs Score
        axes[1, 0].scatter(posts_df['upvote_ratio'], posts_df['score'], 
                          alpha=0.5, c='green', s=30)
        axes[1, 0].set_xlabel('Upvote Ratio')
        axes[1, 0].set_ylabel('Score')
        axes[1, 0].set_title('Upvote Ratio vs Score')
        axes[1, 0].grid(True, alpha=0.3)
        
        # 4. Engagement rate vs Comments
        axes[1, 1].scatter(posts_df['engagement_rate'], posts_df['num_comments'], 
                          alpha=0.5, c='purple', s=30)
        axes[1, 1].set_xlabel('Engagement Rate')
        axes[1, 1].set_ylabel('Number of Comments')
        axes[1, 1].set_title('Engagement Rate vs Comments')
        axes[1, 1].set_xscale('log')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(self.output_dir / 'correlation_scatter.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("Correlation analysis complete")
    
    def user_activity_analysis(self, users_df, posts_df, comments_df):
        """
        Analyze user activity patterns
        
        Args:
            users_df: Users DataFrame
            posts_df: Posts DataFrame
            comments_df: Comments DataFrame
        """
        logger.info("Performing user activity analysis...")
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # 1. User type distribution
        user_type_counts = users_df['user_type'].value_counts()
        axes[0, 0].bar(user_type_counts.index, user_type_counts.values, color='steelblue', alpha=0.7)
        axes[0, 0].set_title('User Type Distribution')
        axes[0, 0].set_xlabel('User Type')
        axes[0, 0].set_ylabel('Count')
        axes[0, 0].tick_params(axis='x', rotation=45)
        
        # 2. Top 20 users by activity
        top_users = users_df.nlargest(20, 'total_activity')
        axes[0, 1].barh(range(20), top_users['total_activity'].values, color='coral')
        axes[0, 1].set_yticks(range(20))
        axes[0, 1].set_yticklabels(top_users['username'].values, fontsize=8)
        axes[0, 1].set_title('Top 20 Most Active Users')
        axes[0, 1].set_xlabel('Total Activity')
        axes[0, 1].invert_yaxis()
        
        # 3. Karma distribution (log scale)
        axes[1, 0].hist(users_df['total_karma'], bins=50, color='green', alpha=0.7, edgecolor='black')
        axes[1, 0].set_title('Distribution of User Karma')
        axes[1, 0].set_xlabel('Total Karma')
        axes[1, 0].set_ylabel('Frequency')
        axes[1, 0].set_xscale('log')
        axes[1, 0].set_yscale('log')
        
        # 4. Account age vs Activity
        axes[1, 1].scatter(users_df['account_age_days'], users_df['total_activity'], 
                          alpha=0.5, c='purple', s=30)
        axes[1, 1].set_title('Account Age vs Activity')
        axes[1, 1].set_xlabel('Account Age (days)')
        axes[1, 1].set_ylabel('Total Activity')
        axes[1, 1].set_yscale('log')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(self.output_dir / 'user_activity_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("User activity analysis complete")
    
    def sentiment_analysis(self, posts_df, comments_df):
        """
        Analyze sentiment patterns
        
        Args:
            posts_df: Posts DataFrame
            comments_df: Comments DataFrame
        """
        logger.info("Performing sentiment analysis...")
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # 1. Sentiment distribution (posts)
        sentiment_counts = posts_df['sentiment_label'].value_counts()
        axes[0, 0].pie(sentiment_counts.values, labels=sentiment_counts.index, autopct='%1.1f%%',
                      colors=['#90EE90', '#FFB6C1', '#87CEEB'], startangle=90)
        axes[0, 0].set_title('Post Sentiment Distribution')
        
        # 2. Sentiment distribution (comments)
        comment_sentiment_counts = comments_df['sentiment_label'].value_counts()
        axes[0, 1].pie(comment_sentiment_counts.values, labels=comment_sentiment_counts.index, 
                      autopct='%1.1f%%', colors=['#90EE90', '#FFB6C1', '#87CEEB'], startangle=90)
        axes[0, 1].set_title('Comment Sentiment Distribution')
        
        # 3. Sentiment over time (posts)
        posts_df_time = posts_df.set_index('created_utc')
        sentiment_over_time = posts_df_time.resample('6H')['sentiment_compound'].mean()
        axes[1, 0].plot(sentiment_over_time.index, sentiment_over_time.values, 
                       color='steelblue', linewidth=2)
        axes[1, 0].axhline(y=0, color='red', linestyle='--', alpha=0.5)
        axes[1, 0].set_title('Average Sentiment Over Time (6-hour intervals)')
        axes[1, 0].set_xlabel('Time')
        axes[1, 0].set_ylabel('Average Sentiment')
        axes[1, 0].grid(True, alpha=0.3)
        axes[1, 0].tick_params(axis='x', rotation=45)
        
        # 4. Sentiment by subreddit
        subreddit_sentiment = posts_df.groupby('subreddit')['sentiment_compound'].mean().sort_values()
        axes[1, 1].barh(range(len(subreddit_sentiment)), subreddit_sentiment.values,
                       color=['red' if x < 0 else 'green' for x in subreddit_sentiment.values],
                       alpha=0.7)
        axes[1, 1].set_yticks(range(len(subreddit_sentiment)))
        axes[1, 1].set_yticklabels(subreddit_sentiment.index)
        axes[1, 1].set_title('Average Sentiment by Subreddit')
        axes[1, 1].set_xlabel('Average Sentiment')
        axes[1, 1].axvline(x=0, color='black', linestyle='--', alpha=0.5)
        
        plt.tight_layout()
        plt.savefig(self.output_dir / 'sentiment_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("Sentiment analysis complete")
    
    def subreddit_comparison(self, posts_df, subreddits_df):
        """
        Compare subreddits
        
        Args:
            posts_df: Posts DataFrame
            subreddits_df: Subreddits DataFrame
        """
        logger.info("Performing subreddit comparison...")
        
        fig, axes = plt.subplots(2, 2, figsize=(16, 12))
        
        # 1. Posts per subreddit
        posts_per_sub = posts_df['subreddit'].value_counts()
        axes[0, 0].bar(posts_per_sub.index, posts_per_sub.values, color='steelblue', alpha=0.7)
        axes[0, 0].set_title('Number of Posts per Subreddit')
        axes[0, 0].set_xlabel('Subreddit')
        axes[0, 0].set_ylabel('Number of Posts')
        axes[0, 0].tick_params(axis='x', rotation=45)
        
        # 2. Average score by subreddit
        avg_score = posts_df.groupby('subreddit')['score'].mean().sort_values(ascending=False)
        axes[0, 1].bar(avg_score.index, avg_score.values, color='coral', alpha=0.7)
        axes[0, 1].set_title('Average Post Score by Subreddit')
        axes[0, 1].set_xlabel('Subreddit')
        axes[0, 1].set_ylabel('Average Score')
        axes[0, 1].tick_params(axis='x', rotation=45)
        
        # 3. Engagement by subreddit (boxplot)
        sns.boxplot(data=posts_df, x='subreddit', y='engagement_rate', ax=axes[1, 0])
        axes[1, 0].set_title('Engagement Rate Distribution by Subreddit')
        axes[1, 0].set_ylabel('Engagement Rate')
        axes[1, 0].set_yscale('log')
        axes[1, 0].tick_params(axis='x', rotation=45)
        
        # 4. Engagement levels by subreddit
        engagement_pivot = pd.crosstab(posts_df['subreddit'], posts_df['engagement_level'], normalize='index') * 100
        engagement_pivot.plot(kind='bar', stacked=True, ax=axes[1, 1], 
                            color=['#FFB6C1', '#FFD700', '#90EE90', '#FF6347'])
        axes[1, 1].set_title('Engagement Level Distribution by Subreddit (%)')
        axes[1, 1].set_xlabel('Subreddit')
        axes[1, 1].set_ylabel('Percentage')
        axes[1, 1].legend(title='Engagement Level')
        axes[1, 1].tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        plt.savefig(self.output_dir / 'subreddit_comparison.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("Subreddit comparison complete")
    
    def create_wordclouds(self, posts_df):
        """
        Create word clouds for each subreddit
        
        Args:
            posts_df: Posts DataFrame
        """
        logger.info("Creating word clouds...")
        
        subreddits = posts_df['subreddit'].unique()
        n_subreddits = len(subreddits)
        
        fig, axes = plt.subplots(1, n_subreddits, figsize=(6*n_subreddits, 6))
        
        if n_subreddits == 1:
            axes = [axes]
        
        for idx, subreddit in enumerate(subreddits):
            # Get text from this subreddit
            subreddit_posts = posts_df[posts_df['subreddit'] == subreddit]
            text = ' '.join(subreddit_posts['title'].astype(str) + ' ' + subreddit_posts['text'].astype(str))
            
            # Create word cloud
            wordcloud = WordCloud(width=800, height=400, background_color='white',
                                colormap='viridis', max_words=100).generate(text)
            
            axes[idx].imshow(wordcloud, interpolation='bilinear')
            axes[idx].set_title(f'r/{subreddit}', fontsize=14, fontweight='bold')
            axes[idx].axis('off')
        
        plt.tight_layout()
        plt.savefig(self.output_dir / 'wordclouds.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("Word clouds created")
    
    def generate_statistical_summary(self, data):
        """
        Generate statistical summary report
        
        Args:
            data: Dictionary with all DataFrames
        """
        logger.info("Generating statistical summary...")
        
        posts_df = data['posts']
        comments_df = data['comments']
        users_df = data['users']
        
        summary = {
            'dataset_overview': {
                'total_posts': len(posts_df),
                'total_comments': len(comments_df),
                'total_users': len(users_df),
                'subreddits': posts_df['subreddit'].unique().tolist(),
                'date_range': {
                    'start': posts_df['created_utc'].min().isoformat(),
                    'end': posts_df['created_utc'].max().isoformat()
                }
            },
            'post_statistics': {
                'score': posts_df['score'].describe().to_dict(),
                'num_comments': posts_df['num_comments'].describe().to_dict(),
                'engagement_rate': posts_df['engagement_rate'].describe().to_dict(),
                'sentiment_compound': posts_df['sentiment_compound'].describe().to_dict(),
                'sentiment_distribution': posts_df['sentiment_label'].value_counts().to_dict()
            },
            'user_statistics': {
                'total_karma': users_df['total_karma'].describe().to_dict(),
                'account_age_days': users_df['account_age_days'].describe().to_dict(),
                'user_type_distribution': users_df['user_type'].value_counts().to_dict(),
                'bot_accounts_detected': int(users_df['is_likely_bot'].sum())
            },
            'comment_statistics': {
                'score': comments_df['score'].describe().to_dict(),
                'depth': comments_df['depth'].describe().to_dict(),
                'sentiment_compound': comments_df['sentiment_compound'].describe().to_dict()
            }
        }
        
        # Save summary
        with open(self.results_dir / 'eda_summary.json', 'w') as f:
            json.dump(summary, f, indent=2, default=str)
        
        logger.info("Statistical summary saved")
        
        return summary
    
    def perform_full_eda(self):
        """
        Perform complete EDA pipeline
        """
        logger.info("Starting comprehensive EDA...")
        
        # Load data
        data = self.load_preprocessed_data()
        
        # Run all analyses
        self.time_series_analysis(data['posts'], data['comments'])
        self.distribution_analysis(data['posts'], data['comments'])
        self.correlation_analysis(data['posts'])
        self.user_activity_analysis(data['users'], data['posts'], data['comments'])
        self.sentiment_analysis(data['posts'], data['comments'])
        self.subreddit_comparison(data['posts'], data['subreddits'])
        self.create_wordclouds(data['posts'])
        
        # Generate summary
        summary = self.generate_statistical_summary(data)
        
        logger.info("EDA complete! All visualizations saved to outputs/figures/")
        
        return summary


def main():
    """Main function"""
    analyzer = EDAAnalyzer()
    summary = analyzer.perform_full_eda()
    
    print("\n" + "="*50)
    print("EDA SUMMARY")
    print("="*50)
    print(f"\nTotal Posts: {summary['dataset_overview']['total_posts']}")
    print(f"Total Comments: {summary['dataset_overview']['total_comments']}")
    print(f"Total Users: {summary['dataset_overview']['total_users']}")
    print(f"\nSubreddits analyzed: {', '.join(summary['dataset_overview']['subreddits'])}")
    print(f"\nSentiment Distribution:")
    for sentiment, count in summary['post_statistics']['sentiment_distribution'].items():
        print(f"  {sentiment}: {count}")
    print(f"\nUser Types:")
    for user_type, count in summary['user_statistics']['user_type_distribution'].items():
        print(f"  {user_type}: {count}")
    print(f"\nBot accounts detected: {summary['user_statistics']['bot_accounts_detected']}")
    print("\nAll visualizations saved to outputs/figures/")


if __name__ == '__main__':
    main()

