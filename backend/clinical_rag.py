"""
Clinical Intelligence RAG Layer
───────────────────────────────
Uses LangChain, FAISS, and HuggingFace Embeddings to retrieve medical
conditions based on symptoms from a CSV knowledge base.
Uses Groq (Llama-3) to synthesize the retrieved context into structured output.

Expects two files in backend/data/:
- Symptom2Disease.csv (columns: label, text)
- ICD10_Codes.csv     (columns: Code, Description)
"""

import os
import json
from pathlib import Path
from dotenv import load_dotenv

import pandas as pd
from langchain_community.document_loaders.csv_loader import CSVLoader
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

# Load .env
load_dotenv(Path(__file__).parent.parent / ".env")
DATA_DIR = Path(__file__).parent / "data"

# Global indices/stores
_vector_store = None
_icd10_db = None

def get_huggingface_embeddings():
    """Initialize lightweight local HF embeddings."""
    # all-MiniLM-L6-v2 is fast and runs easily on CPU without GPU overhead
    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

def initialize_clinical_rag():
    """
    Load CSVs, create documents, and build FAISS vector store.
    Should be called on FastAPI startup.
    """
    global _vector_store, _icd10_db
    
    symptoms_csv = DATA_DIR / "Symptom2Disease.csv"
    icd_csv = DATA_DIR / "ICD10_Codes.csv"

    # 1. Load ICD-10 into a quick lookup dataframe (optional vector DB, but pandas is faster for keyword lookup)
    if icd_csv.exists():
        try:
            _icd10_db = pd.read_csv(icd_csv)
            print(f"[OK] Loaded {len(_icd10_db)} ICD-10 Codes.")
        except Exception as e:
            print(f"[WARN] Failed to load ICD10_Codes.csv: {e}")
    else:
        print(f"[WARN] ICD10_Codes.csv not found at {icd_csv}. Please download it.")

    # 2. Build FAISS index for Symptoms -> Disease
    index_path = DATA_DIR / "faiss_index"
    embeddings = get_huggingface_embeddings()

    if index_path.exists():
        print("[FAST] Loading existing FAISS index from disk...")
        _vector_store = FAISS.load_local(str(index_path), embeddings, allow_dangerous_deserialization=True)
        print("[OK] FAISS index loaded.")
    else:
        if symptoms_csv.exists():
            print("[WAIT] Building new FAISS index from Symptom2Disease.csv (this may take a minute)...")
            # The Kaggle dataset has 'label' (disease) and 'text' (symptom expression).
            # We want to embed the 'text' so we retrieve matched symptoms.
            loader = CSVLoader(
                file_path=str(symptoms_csv), 
                csv_args={"delimiter": ",", "fieldnames": ["idx", "label", "text"]},
                source_column="text"
            )
            # Skip header row if it exists
            documents = loader.load()[1:] 
            
            _vector_store = FAISS.from_documents(documents, embeddings)
            _vector_store.save_local(str(index_path))
            print("[OK] FAISS index built and saved locally.")
        else:
            print(f"[WARN] Symptom2Disease.csv not found at {symptoms_csv}. RAG will not work.")

def dedeuce_specialty(condition: str) -> str:
    """Basic fallback mapping if LLM fails to deduce specialty."""
    cond_lower = condition.lower()
    if any(k in cond_lower for k in ["heart", "coronary", "cardio", "angina"]): return "cardiology"
    if any(k in cond_lower for k in ["bone", "joint", "osteoarthritis", "arthritis"]): return "orthopedics"
    if any(k in cond_lower for k in ["cancer", "neoplasm", "tumor"]): return "oncology"
    if any(k in cond_lower for k in ["brain", "neuro", "stroke"]): return "neurology"
    if any(k in cond_lower for k in ["kidney", "renal"]): return "nephrology"
    if any(k in cond_lower for k in ["stomach", "gastric", "ulcer", "liver"]): return "gastroenterology"
    return "general_medicine"

def get_clinical_assessment(query_symptoms: str, original_query: str) -> dict:
    """
    RAG Pipeline:
    1. Retrieve Top-K matching symptoms/diseases from FAISS.
    2. Pass Context + User Query to Groq LLM.
    3. Return Structured JSON with mandatory safeguards.
    """
    global _vector_store, _icd10_db

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        return {"error": "Groq API Key missing"}

    if not _vector_store:
        return {"error": "FAISS Index not initialized (Missing CSVs?)"}

    # 1. RETRIEVE context from Vector Store
    # Search for exactly what the user is describing (e.g., "my chest hurts when I walk")
    retriever = _vector_store.as_retriever(search_kwargs={"k": 4})
    retrieved_docs = retriever.invoke(query_symptoms)
    
    # Format retrieved rows into a readable context
    context_str = "\n".join([
        f"Match {i+1}: Disease: {doc.page_content.split('label: ')[-1].split(chr(10))[0]} | Symptom Profile: {doc.page_content.split('text: ')[-1]}" 
        for i, doc in enumerate(retrieved_docs)
    ])

    # Try to grab ICD10 samples if we load the DB
    icd10_context = "(No ICD10 DB loaded)"
    if _icd10_db is not None:
        icd10_context = "Use standard ICD-10 knowledge."

    # 2. GENERATE using Groq via LangChain
    llm = ChatGroq(
        groq_api_key=api_key,
        model_name="llama-3.3-70b-versatile",
        temperature=0.1 # Low temp for factual clinical mapping
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are the clinical intelligence layer of a decision-support healthcare navigator in India.
        Your goal is to map user symptoms to a medical condition, deduce the required medical specialty, and identify the most likely ICD-10 code.
        
        Retrieve context from the Vector Database matching the user's symptoms:
        {clinical_context}
        
        ICD-10 Instructions: {icd10_context}
        
        Mandatory Rules:
        1. Base your diagnosis strictly on the provided clinical context. Provide a confidence score (0.0 to 1.0).
        2. Identify the likely Medical Specialty (e.g., cardiology, orthopedics, oncology).
        3. Identify the likely target procedure if intervention is likely. You MUST choose from this exact list: [angiography, angioplasty, bypass_surgery, knee_replacement, arthroscopy, hip_replacement, chemotherapy, robotic_surgery, radiotherapy, spine_surgery, laminectomy, cholecystectomy, laparoscopy, appendectomy, dialysis, cataract_surgery, valve_replacement, hernia_repair, cesarean_section]. If none apply, output null.
        4. ALWAYS include the exact disclaimer provided below.
        
        Respond ONLY with a valid JSON object. Do not output any markdown formatting tags (e.g., ```json).

        Expected JSON format:
        {{
            "condition": "Likely Condition Name",
            "icd10_code": "Relevant Code",
            "medical_specialty": "specialty",
            "likely_procedure": "procedure_name_or_null",
            "confidence_score": 0.85,
            "clinical_reasoning": "Brief explanation of mapping",
            "disclaimer": "This is a decision-support tool for financial and navigational planning, not a medical diagnosis. Please consult a qualified doctor."
        }}
        """),
        ("user", "User Query: {original_query}\nSymptoms to match: {query_symptoms}")
    ])

    chain = prompt | llm

    try:
        response = chain.invoke({
            "clinical_context": context_str,
            "icd10_context": icd10_context,
            "original_query": original_query,
            "query_symptoms": query_symptoms
        })

        # Process output
        raw_output = response.content.strip()
        # Clean potential markdown
        if raw_output.startswith("```json"):
            raw_output = raw_output[7:-3].strip()
        elif raw_output.startswith("```"):
            raw_output = raw_output[3:-3].strip()

        parsed_json = json.loads(raw_output)
        return {"success": True, "data": parsed_json, "retrieved_context": context_str}

    except Exception as e:
        print(f"[WARN] RAG LLM Error: {e}")
        return {"error": str(e)}

# Quick test if run directly
if __name__ == "__main__":
    print("Initialising RAG Pipeline (requires Kaggle CSVs...)")
    initialize_clinical_rag()
    
    if _vector_store:
        test_q = "my grandfather is experiencing severe chest pain and shortness of breath while walking"
        print(f"\nTest Query: {test_q}")
        res = get_clinical_assessment(test_q, test_q)
        print(json.dumps(res, indent=2))
