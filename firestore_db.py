import streamlit as st
import firebase_admin
from firebase_admin import credentials, firestore
import json
import datetime # Performance tracking ke liye

# --- Firestore Initialization ---
# serviceAccountKey.json file ka istemaal karein
# credentials.Certificate ko initialize karein, agar pehle se nahi hua hai
try:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)
except ValueError:
    # App pehle se initialized hai, dobara na karein
    pass

# Firestore database client ko get karein
db = firestore.client()

# --- Study Set Functions (Collaboration) ---

def save_study_set(set_name, flashcards, quizzes, summary):
    """
    Current study set ko Firestore mein save karta hai.
    """
    # Ek naya document 'study_sets' collection mein add karein
    doc_ref = db.collection('study_sets').document() # Automatic ID
    doc_ref.set({
        'set_name': set_name,
        'flashcards_json': json.dumps(flashcards),
        'quizzes_json': json.dumps(quizzes),
        'summary_text': summary,
        'created_at': firestore.SERVER_TIMESTAMP # Taaki hum sort kar sakein
    })
    # Hum naye set ka ID return kar sakte hain taaki use performance se link kar sakein
    return doc_ref.id

def load_all_study_sets():
    """
    Firestore se sabhi study sets ko load karta hai (Collaboration ke liye).
    """
    sets_ref = db.collection('study_sets').order_by('created_at', direction=firestore.Query.DESCENDING).stream()
    
    sets_list = []
    for doc in sets_ref:
        set_data = doc.to_dict()
        sets_list.append({
            "id": doc.id, # Yeh zaroori hai set ko load karne ke liye
            "name": set_data.get('set_name', 'Untitled')
        })
    return sets_list

def load_set_by_id(doc_id):
    """
    Document ID ke zariye ek specific study set ko load karta hai.
    """
    doc_ref = db.collection('study_sets').document(doc_id)
    doc = doc_ref.get()
    
    if doc.exists:
        data = doc.to_dict()
        return {
            "id": doc.id, # ID ko bhi return karein
            "set_name": data.get('set_name'),
            "flashcards": json.loads(data.get('flashcards_json', '[]')),
            "quizzes": json.loads(data.get('quizzes_json', '[]')),
            "summary": data.get('summary_text', '')
        }
    else:
        print(f"Error: Document with ID {doc_id} not found.")
        return None

# --- Performance Tracking Functions (NEW) ---

def save_quiz_performance(set_id, set_name, score, total_questions):
    """
    Ek quiz result ko 'performance' collection mein save karta hai.
    """
    if not set_id:
        print("Error: set_id is None. Cannot save performance.")
        return False
        
    doc_ref = db.collection('performance').document() # Automatic ID
    doc_ref.set({
        'set_id': set_id, # Link to the study_set
        'set_name': set_name,
        'score': score,
        'total_questions': total_questions,
        'percentage': (score / total_questions) * 100 if total_questions > 0 else 0,
        'taken_at': firestore.SERVER_TIMESTAMP
    })
    return True

def load_performance_data():
    """
    Performance history ko load karta hai.
    """
    perf_ref = db.collection('performance').order_by('taken_at', direction=firestore.Query.DESCENDING).stream()
    
    perf_list = []
    for doc in perf_ref:
        data = doc.to_dict()
        # Ensure 'taken_at' is a datetime object for formatting
        if 'taken_at' in data and isinstance(data['taken_at'], datetime.datetime):
            data['taken_at_str'] = data['taken_at'].strftime("%Y-%m-%d %H:%M")
        else:
            data['taken_at_str'] = 'Unknown Date'
            
        perf_list.append(data)
        
    return perf_list