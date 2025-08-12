import chromadb
import pandas as pd
from tqdm import tqdm
import logging
from dotenv import load_dotenv
load_dotenv()
import torch
from sentence_transformers import SentenceTransformer
import os

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Initialize embedding model
def get_embedding_model():
    model_name = 'BAAI/bge-m3'
    device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
    
    logging.info(f"Loading embedding model {model_name} on {device}")
    model = SentenceTransformer(model_name, device=device, trust_remote_code=True)
    return model

import argparse

# Parse command line arguments
parser = argparse.ArgumentParser(description='Create ChromaDB from CSV file')
parser.add_argument('--file-path', type=str, default="data/SNOMED_5000.csv",
                    help='Path to input CSV file')
parser.add_argument('--translation-path', type=str, default="data/snomed_translations_complete.csv",
                    help='Path to translation CSV file')
parser.add_argument('--db-path', type=str, default="db/snomed_bge_m3_chinese.db",
                    help='Path to store ChromaDB database')
parser.add_argument('--collection-name', type=str, default="concepts_with_chinese",
                    help='Name of the collection in ChromaDB')
args = parser.parse_args()

# Use the provided file paths
file_path = args.file_path
translation_path = args.translation_path
db_path = args.db_path
collection_name = args.collection_name

# Ensure the db directory exists
os.makedirs(db_path, exist_ok=True)

# Initialize ChromaDB
client = chromadb.PersistentClient(path=db_path)

# Check if collection exists and delete if it does
try:
    existing_collections = client.list_collections()
    for collection in existing_collections:
        if collection.name == collection_name:
            client.delete_collection(collection_name)
            logging.info(f"Deleted existing collection: {collection_name}")
except Exception as e:
    logging.error(f"Error checking/deleting collection: {e}")

# Create a new collection
collection = client.create_collection(
    name=collection_name,
    metadata={"description": "SNOMED-CT Concepts with Chinese translations"}
)
logging.info(f"Created new collection: {collection_name}")

# Load embedding model
embedding_model = get_embedding_model()

# Load main data
logging.info("Loading data from CSV")
df = pd.read_csv(file_path, dtype=str, low_memory=False).fillna("NA")

# Load translation data if it exists
translations = {}
if os.path.exists(translation_path):
    logging.info("Loading translation data")
    translation_df = pd.read_csv(translation_path, dtype=str)
    translations = dict(zip(translation_df['concept_name'], translation_df['chinese_translation']))
    logging.info(f"Loaded {len(translations)} translations")

# Process in batches
batch_size = 1024

for start_idx in tqdm(range(0, len(df), batch_size), desc="Processing batches"):
    end_idx = min(start_idx + batch_size, len(df))
    batch_df = df.iloc[start_idx:end_idx]
    
    # Prepare documents
    docs = []
    ids = []
    metadatas = []
    
    for idx, (_, row) in enumerate(batch_df.iterrows()):
        # Get Chinese translation if available
        chinese_translation = translations.get(row['concept_name'], "")
        
        # Create document text with both English and Chinese
        doc_parts = [row['concept_name']]
        if chinese_translation:
            doc_parts.append(chinese_translation)
        doc_text = " ".join(doc_parts)
        docs.append(doc_text)
        
        # Create unique ID
        doc_id = f"{row['concept_id']}_{start_idx + idx}"
        ids.append(doc_id)
        
        # Create metadata
        metadata = {
            "concept_id": str(row['concept_id']),
            "concept_name": str(row['concept_name']),
            "chinese_translation": chinese_translation,
            "domain_id": str(row['domain_id']),
            "vocabulary_id": str(row['vocabulary_id']),
            "concept_class_id": str(row['concept_class_id']),
            "standard_concept": str(row['standard_concept']),
            "concept_code": str(row['concept_code']),
            "valid_start_date": str(row['valid_start_date']),
            "valid_end_date": str(row['valid_end_date']),
            "input_file": file_path
        }
        metadatas.append(metadata)
    
    # Generate embeddings
    try:
        # ChromaDB will handle embedding generation if we provide the documents
        # But we'll use sentence_transformers directly to have more control
        embeddings = embedding_model.encode(docs, show_progress_bar=False).tolist()
        logging.info(f"Generated embeddings for batch {start_idx // batch_size + 1}")
    except Exception as e:
        logging.error(f"Error generating embeddings for batch {start_idx // batch_size + 1}: {e}")
        continue
    
    # Insert data
    try:
        collection.add(
            documents=docs,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        logging.info(f"Inserted batch {start_idx // batch_size + 1}")
    except Exception as e:
        logging.error(f"Error inserting batch {start_idx // batch_size + 1}: {e}")

logging.info("Insert process completed.")

# Example query
query = "SOB"
logging.info(f"Performing example query: '{query}'")

# Generate query embedding
query_embedding = embedding_model.encode(query).tolist()

# Search with embedding
search_result = collection.query(
    query_embeddings=[query_embedding],
    n_results=5,
    include=["documents", "metadatas", "distances"]
)
logging.info(f"Search result for '{query}': {search_result}")

# Query by metadata
query_result = collection.get(
    where={"concept_name": "Dyspnea"},
    limit=5
)
logging.info(f"Query result for concept_name == 'Dyspnea': {query_result}")