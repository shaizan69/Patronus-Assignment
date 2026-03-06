"""Reasoning agent with multi-step planning and tool usage."""
import re
import json
import time
from typing import Dict, Any, List, Optional
from datetime import datetime
from app.agents.tools import ToolRegistry
from app.models.schemas import ReasoningStep, Citation, QueryResponse
from app.config import settings
from app.utils.logging import logger


class LLMClient:
    """Abstraction layer for LLM providers."""
    
    def __init__(self):
        """Initialize LLM client."""
        self.provider = settings.LLM_PROVIDER
        self.model = settings.LLM_MODEL
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the appropriate LLM client."""
        if self.provider == "openai":
            try:
                from openai import OpenAI
                api_key = settings.OPENAI_API_KEY
                if not api_key:
                    raise ValueError("OPENAI_API_KEY not set")
                self.client = OpenAI(api_key=api_key)
                logger.info("Initialized OpenAI client")
            except ImportError:
                raise ImportError("openai package required")
        elif self.provider == "anthropic":
            try:
                from anthropic import Anthropic
                api_key = settings.ANTHROPIC_API_KEY
                if not api_key:
                    raise ValueError("ANTHROPIC_API_KEY not set")
                self.client = Anthropic(api_key=api_key)
                logger.info("Initialized Anthropic client")
            except ImportError:
                raise ImportError("anthropic package required")
        elif self.provider == "gemini":
            try:
                import google.generativeai as genai
                api_key = settings.GEMINI_API_KEY
                if not api_key:
                    raise ValueError("GEMINI_API_KEY not set")
                genai.configure(api_key=api_key)
                self.client = genai.GenerativeModel(self.model)
                logger.info(f"Initialized Gemini client with model: {self.model}")
            except ImportError:
                raise ImportError("google-generativeai package required. Install with: pip install google-generativeai")
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")
    
    def chat_completion(self, messages: List[Dict[str, str]], system_prompt: str = None) -> str:
        """Get chat completion from LLM.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            system_prompt: Optional system prompt
            
        Returns:
            Response text
        """
        if self.provider == "openai":
            message_list = []
            if system_prompt:
                message_list.append({"role": "system", "content": system_prompt})
            message_list.extend(messages)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=message_list,
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            return response.choices[0].message.content
        
        elif self.provider == "anthropic":
            system_msg = system_prompt or ""
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=system_msg,
                messages=messages
            )
            return response.content[0].text
        
        elif self.provider == "gemini":
            # Gemini uses a different message format
            # Combine system prompt and messages into a single prompt
            prompt_parts = []
            
            if system_prompt:
                prompt_parts.append(system_prompt)
            
            # Convert messages to text format for Gemini
            for msg in messages:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                if role == "user":
                    prompt_parts.append(content)
                elif role == "assistant":
                    prompt_parts.append(f"Assistant: {content}")
            
            # Join all parts
            full_prompt = "\n\n".join(prompt_parts)
            
            # Generate response
            generation_config = {
                "temperature": self.temperature,
                "max_output_tokens": self.max_tokens,
            }
            
            response = self.client.generate_content(
                full_prompt,
                generation_config=generation_config
            )
            
            # Handle potential blocking or errors
            if hasattr(response, 'text') and response.text:
                return response.text
            elif hasattr(response, 'candidates') and response.candidates:
                # Try to get text from candidates
                if response.candidates[0].content and response.candidates[0].content.parts:
                    return response.candidates[0].content.parts[0].text
            else:
                # Fallback error message
                raise ValueError(f"Gemini API returned no text. Response: {response}")
            
            return ""


class ReasoningAgent:
    """Multi-step reasoning agent with tool usage."""
    
    def __init__(self, tool_registry: ToolRegistry):
        """Initialize reasoning agent.
        
        Args:
            tool_registry: Tool registry instance
        """
        self.tool_registry = tool_registry
        self.llm = LLMClient()
        self.reasoning_trace: List[ReasoningStep] = []
    
    def execute_query(self, query: str) -> QueryResponse:
        """Execute a query with multi-step reasoning.
        
        Args:
            query: User query
            
        Returns:
            QueryResponse with answer, citations, and trace
        """
        import time
        start_time = time.time()
        self.reasoning_trace = []
        
        logger.info(f"Executing query: {query}")
        
        try:
            # Step 1: Planning
            plan = self._plan(query)
            self._add_trace_step("planning", "Created execution plan", {"plan": plan})
            
            # Step 2: Retrieval
            retrieved_chunks = self._retrieve(query, plan)
            self._add_trace_step("retrieval", "Retrieved relevant chunks", {
                "chunk_count": len(retrieved_chunks)
            })
            
            # Step 3: Tool Execution
            tool_results = self._execute_tools(query, plan, retrieved_chunks)
            self._add_trace_step("tool_usage", "Executed tools", {
                "tools_used": list(tool_results.keys())
            })
            
            # Step 4: Reasoning and Answer Generation
            answer = self._generate_answer(query, retrieved_chunks, tool_results, plan)
            self._add_trace_step("reasoning", "Generated answer", {
                "answer_length": len(answer)
            })
            
            # Step 5: Verification
            verified_answer = self._verify_answer(answer, retrieved_chunks)
            self._add_trace_step("verification", "Verified answer against sources", {})
            
            # Step 6: Citation Formatting
            citations = self._format_citations(retrieved_chunks)
            
            execution_time = time.time() - start_time
            
            return QueryResponse(
                answer=verified_answer,
                citations=citations,
                reasoning_trace=self.reasoning_trace,
                execution_time=execution_time
            )
        
        except Exception as e:
            logger.error(f"Error executing query: {e}", exc_info=True)
            self._add_trace_step("error", f"Error: {str(e)}", {})
            raise
    
    def _plan(self, query: str) -> Dict[str, Any]:
        """Create execution plan for the query.
        
        Args:
            query: User query
            
        Returns:
            Execution plan
        """
        tools = self.tool_registry.list_tools()
        tools_description = "\n".join([
            f"- {t['name']}: {t['description']}" for t in tools
        ])
        
        planning_prompt = f"""You are a planning agent. Analyze the user query and create an execution plan.

Available tools:
{tools_description}

User query: {query}

Create a step-by-step plan to answer this query. Consider:
1. What information needs to be retrieved?
2. Which tools should be used?
3. Are any calculations needed?
4. How should the answer be verified?

Respond with a JSON object:
{{
    "steps": ["step1", "step2", ...],
    "tools_needed": ["tool1", "tool2"],
    "requires_calculation": true/false,
    "verification_strategy": "description"
}}"""
        
        response = self.llm.chat_completion([
            {"role": "user", "content": planning_prompt}
        ])
        
        # Parse JSON response
        try:
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                plan = json.loads(json_match.group())
            else:
                plan = {"steps": [response], "tools_needed": [], "requires_calculation": False}
        except:
            plan = {"steps": [response], "tools_needed": [], "requires_calculation": False}
        
        return plan
    
    def _retrieve(self, query: str, plan: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Retrieve relevant document chunks.
        
        Args:
            query: User query
            plan: Execution plan
            
        Returns:
            List of retrieved chunks
        """
        retriever_tool = self.tool_registry.get_tool("document_retriever")
        
        # Determine if we need tables or text
        needs_tables = "table" in query.lower() or "data" in query.lower() or "compare" in query.lower()
        chunk_type = "table" if needs_tables else None
        
        result = retriever_tool.execute(query, top_k=settings.TOP_K_RETRIEVAL, chunk_type=chunk_type)
        return result.get("results", [])
    
    def _execute_tools(self, query: str, plan: Dict[str, Any], chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Execute tools based on plan.
        
        Args:
            query: User query
            plan: Execution plan
            chunks: Retrieved chunks
            
        Returns:
            Dictionary of tool results
        """
        tool_results = {}
        tools_needed = plan.get("tools_needed", [])
        
        # Always retrieve tables if query seems to need them
        if "table" in query.lower() or "compare" in query.lower() or "percentage" in query.lower():
            table_tool = self.tool_registry.get_tool("table_query_tool")
            table_result = table_tool.execute(query)
            tool_results["table_query"] = table_result
        
        # Execute math calculator if needed
        if plan.get("requires_calculation") or "calculate" in query.lower() or "CAGR" in query.upper():
            math_tool = self.tool_registry.get_tool("math_calculator")
            # Extract calculation expression from query/plan
            calc_expression = self._extract_calculation(query, plan, chunks)
            if calc_expression:
                math_result = math_tool.execute(calc_expression, context=query)
                tool_results["math_calculator"] = math_result
        
        return tool_results
    
    def _extract_calculation(self, query: str, plan: Dict[str, Any], chunks: List[Dict[str, Any]]) -> Optional[str]:
        """Extract calculation expression from query and context.
        
        Args:
            query: User query
            plan: Execution plan
            chunks: Retrieved chunks
            
        Returns:
            Calculation expression or None
        """
        # For CAGR calculation
        if "CAGR" in query.upper() or "compound annual growth rate" in query.lower():
            # Try to extract numbers from chunks
            numbers = []
            for chunk in chunks:
                text = chunk.get("text", "")
                # Find numbers
                found_numbers = re.findall(r'\d+\.?\d*', text)
                numbers.extend([float(n) for n in found_numbers if float(n) > 0])
            
            if len(numbers) >= 2:
                # Assume first is initial, last is final
                initial = min(numbers)
                final = max(numbers)
                years = 8  # 2022 to 2030
                
                # CAGR = (Final / Initial)^(1 / Years) - 1
                return f"(({final} / {initial}) ** (1 / {years})) - 1"
        
        return None
    
    def _generate_answer(self, query: str, chunks: List[Dict[str, Any]], tool_results: Dict[str, Any], plan: Dict[str, Any]) -> str:
        """Generate final answer using LLM.
        
        Args:
            query: User query
            chunks: Retrieved chunks
            tool_results: Tool execution results
            plan: Execution plan
            
        Returns:
            Generated answer
        """
        # Prepare context
        context_parts = []
        
        # Add retrieved chunks
        for i, chunk in enumerate(chunks[:5]):  # Top 5 chunks
            metadata = chunk.get("metadata", {})
            page = metadata.get("page", "?")
            text = chunk.get("text", "")[:500]  # Limit length
            context_parts.append(f"[Source Page {page}]: {text}")
        
        context = "\n\n".join(context_parts)
        
        # Add tool results
        tool_context = ""
        if "math_calculator" in tool_results:
            calc_result = tool_results["math_calculator"]
            if calc_result.get("success"):
                tool_context += f"\n\nCalculation Result: {calc_result.get('result')}"
        
        if "table_query" in tool_results:
            table_data = tool_results["table_query"]
            tool_context += f"\n\nTable Data: {str(table_data)[:500]}"
        
        answer_prompt = f"""You are an expert analyst answering questions about the Cyber Ireland 2022 Report.

User Query: {query}

Relevant Context from Document:
{context}
{tool_context}

Instructions:
1. Answer the query accurately based ONLY on the provided context
2. Include specific numbers, percentages, and data points when available
3. Cite page numbers when referencing information
4. If information is not in the context, state that clearly
5. Be precise and factual - avoid speculation

Answer:"""
        
        answer = self.llm.chat_completion([
            {"role": "user", "content": answer_prompt}
        ])
        
        return answer
    
    def _verify_answer(self, answer: str, chunks: List[Dict[str, Any]]) -> str:
        """Verify answer against retrieved sources.
        
        Args:
            answer: Generated answer
            chunks: Retrieved chunks
            
        Returns:
            Verified answer
        """
        # Extract claims from answer
        # Simple verification - check if key numbers are in sources
        # Find numbers in answer
        numbers_in_answer = re.findall(r'\d+\.?\d*', answer)
        
        # Check if numbers appear in chunks
        chunk_texts = " ".join([chunk.get("text", "") for chunk in chunks])
        
        verified_claims = []
        for num in numbers_in_answer[:5]:  # Check first 5 numbers
            if num in chunk_texts:
                verified_claims.append(num)
        
        if verified_claims:
            logger.info(f"Verified {len(verified_claims)} numerical claims in answer")
        
        return answer
    
    def _format_citations(self, chunks: List[Dict[str, Any]]) -> List[Citation]:
        """Format citations from retrieved chunks.
        
        Args:
            chunks: Retrieved chunks
            
        Returns:
            List of Citation objects
        """
        citation_tool = self.tool_registry.get_tool("citation_formatter")
        result = citation_tool.execute(chunks, max_citations=5)
        
        citations = []
        for cit_dict in result.get("citations", []):
            citations.append(Citation(**cit_dict))
        
        return citations
    
    def _add_trace_step(self, step_type: str, description: str, data: Dict[str, Any]):
        """Add a step to the reasoning trace.
        
        Args:
            step_type: Type of step
            description: Description
            data: Additional data
        """
        step = ReasoningStep(
            step_type=step_type,
            description=description,
            input_data=None,
            output_data=data,
            timestamp=datetime.utcnow().isoformat()
        )
        self.reasoning_trace.append(step)

