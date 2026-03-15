import pandas as pd
import re
from nltk.corpus import stopwords
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
import pickle

# Download stopwords if not already
import nltk
nltk.download('stopwords')

stop_words = set(stopwords.words('english'))

def preprocess_text(text):
    if pd.isna(text):
        return ""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    words = text.split()
    filtered = [w for w in words if w not in stop_words]
    return " ".join(filtered)

def load_and_preprocess_data():
    # Load training data
    df = pd.read_csv('datasets/training_data.csv')
    
    # Remove null values
    df.dropna(inplace=True)
    
    # Preprocess text columns
    df['student_interest'] = df['student_interest'].apply(preprocess_text)
    df['preferred_stream'] = df['preferred_stream'].apply(preprocess_text)
    
    # Combine features for vectorization
    df['combined_features'] = df['student_interest'] + " " + df['preferred_stream'] + " " + df['location']
    
    # TF-IDF Vectorization
    vectorizer = TfidfVectorizer(max_features=1000)
    X = vectorizer.fit_transform(df['combined_features'])
    
    # Labels
    y = df['recommended_course']
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Save vectorizer
    with open('models/vectorizer.pkl', 'wb') as f:
        pickle.dump(vectorizer, f)
    
    return X_train, X_test, y_train, y_test

if __name__ == "__main__":
    X_train, X_test, y_train, y_test = load_and_preprocess_data()
    print("Data preprocessing completed.")
    print(f"Training samples: {X_train.shape[0]}, Test samples: {X_test.shape[0]}")
