"""
Main Orchestration Script
Runs the complete Reddit Graph Analytics pipeline
"""

import argparse
import sys
from pathlib import Path
import logging

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from data_collection import RedditCollector
from data_ingestion import DataIngestor
from preprocessing import DataPreprocessor
from eda_analysis import EDAAnalyzer
from neo4j_loader import Neo4jLoader
from simple_queries import SimpleQueries
from complex_queries import ComplexQueries
from visualization import GraphVisualizer

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('pipeline.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def print_banner():
    """Print project banner"""
    banner = """
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║          REDDIT GRAPH ANALYTICS PLATFORM                     ║
    ║          Real-time Social Network Analysis                   ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)


def run_data_collection():
    """Step 1: Collect Reddit data"""
    print("\n" + "="*60)
    print("STEP 1: DATA COLLECTION")
    print("="*60)
    
    collector = RedditCollector()
    collector.collect_batch_data()
    
    print("✓ Data collection complete!")


def run_data_ingestion():
    """Step 2: Ingest and clean data"""
    print("\n" + "="*60)
    print("STEP 2: DATA INGESTION & CLEANING")
    print("="*60)
    
    ingestor = DataIngestor()
    data = ingestor.ingest_and_clean()
    
    print(f"✓ Ingested {len(data['posts'])} posts, {len(data['comments'])} comments, {len(data['users'])} users")


def run_preprocessing():
    """Step 3: Preprocess data"""
    print("\n" + "="*60)
    print("STEP 3: DATA PREPROCESSING")
    print("="*60)
    
    preprocessor = DataPreprocessor()
    data = preprocessor.preprocess_all()
    
    print("✓ Preprocessing complete!")
    print(f"  - Sentiment analysis done")
    print(f"  - Engagement metrics calculated")
    print(f"  - User types classified")


def run_eda():
    """Step 4: Exploratory Data Analysis"""
    print("\n" + "="*60)
    print("STEP 4: EXPLORATORY DATA ANALYSIS")
    print("="*60)
    
    analyzer = EDAAnalyzer()
    summary = analyzer.perform_full_eda()
    
    print("✓ EDA complete!")
    print(f"  - {len(list(Path('outputs/figures').glob('*.png')))} visualizations created")
    print(f"  - Statistical summary saved")


def run_neo4j_loading():
    """Step 5: Load data into Neo4j"""
    print("\n" + "="*60)
    print("STEP 5: NEO4J DATABASE LOADING")
    print("="*60)
    
    loader = Neo4jLoader()
    try:
        loader.load_all_data()
        print("✓ Data loaded into Neo4j successfully!")
    finally:
        loader.close()


def run_simple_queries():
    """Step 6: Run simple queries"""
    print("\n" + "="*60)
    print("STEP 6: SIMPLE QUERIES")
    print("="*60)
    
    queries = SimpleQueries()
    try:
        results = queries.run_all_simple_queries()
        print("✓ All simple queries executed!")
        print(f"  - {len(results)} query results saved")
    finally:
        queries.close()


def run_complex_queries():
    """Step 7: Run complex queries"""
    print("\n" + "="*60)
    print("STEP 7: COMPLEX QUERIES (GRAPH ALGORITHMS)")
    print("="*60)
    
    queries = ComplexQueries()
    try:
        results = queries.run_all_complex_queries()
        print("✓ All complex queries executed!")
        print(f"  - User influence analysis complete")
        print(f"  - Community detection complete")
        print(f"  - Sentiment propagation analyzed")
        print(f"  - Viral cascades identified")
    finally:
        queries.close()


def run_visualizations():
    """Step 8: Create visualizations"""
    print("\n" + "="*60)
    print("STEP 8: VISUALIZATION GENERATION")
    print("="*60)
    
    visualizer = GraphVisualizer()
    try:
        visualizer.create_all_visualizations()
        print("✓ All visualizations created!")
        print(f"  - Interactive network graphs")
        print(f"  - Statistical plots")
        print(f"  - Community visualizations")
    finally:
        visualizer.close()


def run_full_pipeline():
    """Run the complete pipeline"""
    print_banner()
    
    print("\nStarting complete Reddit Graph Analytics pipeline...\n")
    
    steps = [
        ("Data Collection", run_data_collection),
        ("Data Ingestion", run_data_ingestion),
        ("Preprocessing", run_preprocessing),
        ("EDA", run_eda),
        ("Neo4j Loading", run_neo4j_loading),
        ("Simple Queries", run_simple_queries),
        ("Complex Queries", run_complex_queries),
        ("Visualizations", run_visualizations)
    ]
    
    for i, (step_name, step_func) in enumerate(steps, 1):
        try:
            logger.info(f"Starting {step_name}...")
            step_func()
            logger.info(f"{step_name} completed successfully")
        except Exception as e:
            logger.error(f"Error in {step_name}: {e}", exc_info=True)
            print(f"\n✗ Error in {step_name}: {e}")
            print("Pipeline stopped. Check pipeline.log for details.")
            return False
    
    print("\n" + "="*60)
    print("PIPELINE COMPLETE! 🎉")
    print("="*60)
    print("\nResults:")
    print(f"  - Raw data: data/raw/")
    print(f"  - Processed data: data/processed/")
    print(f"  - Query results: outputs/results/")
    print(f"  - Visualizations: outputs/figures/")
    print(f"  - Log file: pipeline.log")
    print("\nYour instructor will be impressed! 🚀")
    
    return True


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Reddit Graph Analytics Platform',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run full pipeline
  python main.py --all

  # Run specific steps
  python main.py --collect
  python main.py --eda
  python main.py --queries
  
  # Run from Neo4j loading onwards (if data already collected)
  python main.py --neo4j --queries --viz
        """
    )
    
    parser.add_argument('--all', action='store_true', help='Run complete pipeline')
    parser.add_argument('--collect', action='store_true', help='Collect Reddit data')
    parser.add_argument('--ingest', action='store_true', help='Ingest and clean data')
    parser.add_argument('--preprocess', action='store_true', help='Preprocess data')
    parser.add_argument('--eda', action='store_true', help='Run EDA')
    parser.add_argument('--neo4j', action='store_true', help='Load data into Neo4j')
    parser.add_argument('--queries', action='store_true', help='Run all queries')
    parser.add_argument('--simple-queries', action='store_true', help='Run simple queries only')
    parser.add_argument('--complex-queries', action='store_true', help='Run complex queries only')
    parser.add_argument('--viz', action='store_true', help='Create visualizations')
    
    args = parser.parse_args()
    
    # If no arguments, show help
    if len(sys.argv) == 1:
        parser.print_help()
        return
    
    print_banner()
    
    # Run full pipeline
    if args.all:
        run_full_pipeline()
        return
    
    # Run individual steps
    if args.collect:
        run_data_collection()
    
    if args.ingest:
        run_data_ingestion()
    
    if args.preprocess:
        run_preprocessing()
    
    if args.eda:
        run_eda()
    
    if args.neo4j:
        run_neo4j_loading()
    
    if args.simple_queries or args.queries:
        run_simple_queries()
    
    if args.complex_queries or args.queries:
        run_complex_queries()
    
    if args.viz:
        run_visualizations()
    
    print("\n✓ Requested operations complete!")


if __name__ == '__main__':
    main()

