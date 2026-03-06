"""Simple interactive query script for the RAG system."""
import requests
import json
import sys
from datetime import datetime
from pathlib import Path

API_URL = "http://localhost:8000"
RESULTS_FILE = "result.json"

def load_results():
    """Load existing results from JSON file."""
    if Path(RESULTS_FILE).exists():
        try:
            with open(RESULTS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, ValueError):
            return []
    return []

def save_result(query: str, result: dict):
    """Save query result to JSON file."""
    results = load_results()
    
    # Add query and timestamp to result (without reasoning_trace)
    result_entry = {
        "query": query,
        "timestamp": datetime.now().isoformat(),
        "answer": result.get("answer", ""),
        "citations": result.get("citations", []),
        "execution_time": result.get("execution_time", 0),
        "reasoning_steps": len(result.get("reasoning_trace", []))
    }
    
    results.append(result_entry)
    
    # Save to file
    with open(RESULTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Result saved to {RESULTS_FILE}")

def query_rag(question: str):
    """Query the RAG system with a question."""
    try:
        print(f"\n🔍 Querying: {question}\n")
        print("⏳ Processing...")
        
        response = requests.post(
            f"{API_URL}/query",
            json={"query": question},
            timeout=120
        )
        response.raise_for_status()
        result = response.json()
        
        # Display answer
        print("\n" + "="*80)
        print("📝 ANSWER:")
        print("="*80)
        print(result["answer"])
        print()
        
        # Display citations
        if result.get("citations"):
            print("📚 CITATIONS:")
            print("-"*80)
            for i, cit in enumerate(result["citations"], 1):
                print(f"\n{i}. Page {cit['page']}")
                print(f"   {cit['text'][:200]}...")
        
        # Display execution info
        print("\n" + "-"*80)
        print(f"⏱️  Execution Time: {result.get('execution_time', 0):.2f}s")
        print(f"🔧 Reasoning Steps: {len(result.get('reasoning_trace', []))}")
        print("="*80)
        
        # Save result to JSON file
        save_result(question, result)
        
        return result
    
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Could not connect to API.")
        print("   Make sure the server is running: python -m app.main")
        return None
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        return None


if __name__ == "__main__":
    print("="*80)
    print("🤖 Cyber Ireland 2022 Report - RAG Query System")
    print("="*80)
    print("\nEnter your questions about the Cyber Ireland 2022 Report.")
    print("Type 'exit' or 'quit' to stop.\n")
    
    # If question provided as command line argument
    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])
        query_rag(question)
    else:
        # Interactive mode
        while True:
            try:
                question = input("\n💬 Your question: ").strip()
                
                if not question:
                    continue
                
                if question.lower() in ['exit', 'quit', 'q']:
                    print("\n👋 Goodbye!")
                    break
                
                query_rag(question)
                
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")

