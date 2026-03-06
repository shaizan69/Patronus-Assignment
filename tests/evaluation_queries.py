"""Evaluation queries for testing the system."""
import json
import requests
import time
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path


class EvaluationRunner:
    """Runs evaluation queries and validates results."""
    
    def __init__(self, api_url: str = "http://localhost:8000"):
        """Initialize evaluation runner.
        
        Args:
            api_url: Base URL of the API
        """
        self.api_url = api_url
        self.results = []
    
    def run_evaluation(self) -> Dict[str, Any]:
        """Run all evaluation queries.
        
        Returns:
            Dictionary with evaluation results
        """
        print("=" * 80)
        print("CYBER IRELAND REPORT QUERY SYSTEM - EVALUATION")
        print("=" * 80)
        
        test_queries = [
            {
                "name": "Test 1: Verification Challenge",
                "query": "What is the total number of jobs reported, and where exactly is this stated?",
                "expected": {
                    "has_number": True,
                    "has_page_citation": True,
                    "has_exact_quote": True
                }
            },
            {
                "name": "Test 2: Data Synthesis Challenge",
                "query": "Compare the concentration of 'Pure-Play' cybersecurity firms in the South-West against the National Average.",
                "expected": {
                    "has_comparison": True,
                    "has_regional_data": True,
                    "has_national_average": True
                }
            },
            {
                "name": "Test 3: Forecasting Challenge",
                "query": "Based on our 2022 baseline and the stated 2030 job target, what is the required compound annual growth rate (CAGR) to hit that goal?",
                "expected": {
                    "has_2022_baseline": True,
                    "has_2030_target": True,
                    "has_cagr_calculation": True,
                    "has_calculation_result": True
                }
            }
        ]
        
        all_results = []
        
        for test in test_queries:
            print(f"\n{test['name']}")
            print("-" * 80)
            print(f"Query: {test['query']}")
            print()
            
            result = self._execute_query(test)
            # Add query to result for saving
            result["query"] = test["query"]
            all_results.append(result)
            
            # Print results
            print(f"Answer: {result['answer'][:200]}...")
            print(f"\nCitations: {len(result['citations'])}")
            for cit in result['citations']:
                print(f"  - Page {cit['page']}: {cit['text'][:100]}...")
            
            print(f"\nExecution Time: {result['execution_time']:.2f}s")
            print(f"Reasoning Steps: {len(result['reasoning_trace'])}")
            
            # Validate
            validation = self._validate_result(result, test['expected'])
            print(f"\nValidation: {validation['status']}")
            if validation['issues']:
                print(f"Issues: {', '.join(validation['issues'])}")
        
        # Save results
        self._save_results(all_results)
        
        return {
            "tests": all_results,
            "summary": self._generate_summary(all_results)
        }
    
    def _execute_query(self, test: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single query.
        
        Args:
            test: Test definition
            
        Returns:
            Query result
        """
        try:
            response = requests.post(
                f"{self.api_url}/query",
                json={"query": test["query"]},
                timeout=120
            )
            response.raise_for_status()
            return response.json()
        
        except Exception as e:
            print(f"Error executing query: {e}")
            return {
                "error": str(e),
                "answer": "",
                "citations": [],
                "reasoning_trace": [],
                "execution_time": 0
            }
    
    def _validate_result(self, result: Dict[str, Any], expected: Dict[str, Any]) -> Dict[str, Any]:
        """Validate query result against expectations.
        
        Args:
            result: Query result
            expected: Expected properties
            
        Returns:
            Validation result
        """
        issues = []
        answer = result.get("answer", "").lower()
        citations = result.get("citations", [])
        
        if expected.get("has_number"):
            import re
            if not re.search(r'\d+', answer):
                issues.append("Missing numerical value")
        
        if expected.get("has_page_citation"):
            if not citations or not any(c.get("page") for c in citations):
                issues.append("Missing page citation")
        
        if expected.get("has_exact_quote"):
            if not citations or not any(c.get("text") for c in citations):
                issues.append("Missing exact quote")
        
        if expected.get("has_comparison"):
            if "compare" not in answer and "versus" not in answer and "vs" not in answer:
                issues.append("Missing comparison")
        
        if expected.get("has_cagr_calculation"):
            if "cagr" not in answer and "compound annual growth rate" not in answer:
                issues.append("Missing CAGR calculation")
        
        if expected.get("has_calculation_result"):
            import re
            # Look for percentage or decimal result
            if not re.search(r'\d+\.?\d*%', answer) and not re.search(r'0\.\d+', answer):
                issues.append("Missing calculation result")
        
        return {
            "status": "PASS" if not issues else "FAIL",
            "issues": issues
        }
    
    def _save_results(self, results: List[Dict[str, Any]]):
        """Save evaluation results to file.
        
        Args:
            results: List of test results
        """
        # Format results for result.json
        formatted_results = []
        for result in results:
            # Extract query from test context if available
            query = result.get("query", "Unknown query")
            formatted_result = {
                "query": query,
                "timestamp": datetime.now().isoformat(),
                "answer": result.get("answer", ""),
                "citations": result.get("citations", []),
                "execution_time": result.get("execution_time", 0),
                "reasoning_steps": len(result.get("reasoning_trace", []))
            }
            formatted_results.append(formatted_result)
        
        # Save to result.json (main file)
        result_file = Path("result.json")
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(formatted_results, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Results saved to: {result_file}")
        
        # Also save to logs for backup
        output_file = Path("logs/evaluation_results.json")
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
    
    def _generate_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate evaluation summary.
        
        Args:
            results: List of test results
            
        Returns:
            Summary dictionary
        """
        total_tests = len(results)
        avg_time = sum(r.get("execution_time", 0) for r in results) / total_tests if total_tests > 0 else 0
        
        return {
            "total_tests": total_tests,
            "average_execution_time": avg_time,
            "total_citations": sum(len(r.get("citations", [])) for r in results)
        }


if __name__ == "__main__":
    import sys
    
    api_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    
    runner = EvaluationRunner(api_url)
    results = runner.run_evaluation()
    
    print("\n" + "=" * 80)
    print("EVALUATION SUMMARY")
    print("=" * 80)
    print(json.dumps(results["summary"], indent=2))

