#!/usr/bin/env python3
"""
HEB Shopping Agent - Local Server

FastAPI server that provides AI-powered shopping assistance to the browser extension.
The server handles AWS Bedrock authentication and AI reasoning while the extension
handles HEB.com DOM operations and authentication.
"""

import os
import json
import uvicorn
from datetime import datetime
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from heb_shopping_agent import HEBShoppingAgent
from heb_shopping_agent.agent import create_agent_with_bedrock

# Pydantic models for API requests/responses
class SearchRequest(BaseModel):
    query: str
    max_results: Optional[int] = 20

class ProductData(BaseModel):
    id: str
    name: str
    price: Optional[float] = None
    brand: Optional[str] = None
    category: Optional[str] = None
    in_stock: Optional[bool] = True
    product_url: Optional[str] = None

class ProcessItemRequest(BaseModel):
    item_name: str
    category: str
    quantity: int
    target_size: str
    products: List[ProductData]
    notes: Optional[str] = None

class CartOperationRequest(BaseModel):
    operation: str  # "add", "update", "remove"
    product_id: str
    sku_id: Optional[str] = None
    quantity: Optional[int] = 1
    product_name: Optional[str] = None

class ShoppingPlanRequest(BaseModel):
    plan_path: str

class CheckpointResolveRequest(BaseModel):
    checkpoint_id: str
    response: Dict[str, Any]

class ProcessParallelRequest(BaseModel):
    item_names: List[str]
    max_parallel: int = 5

# Initialize FastAPI app
app = FastAPI(
    title="HEB Shopping Agent API",
    description="Local server for AI-powered grocery shopping assistance",
    version="1.0.0"
)

# Add CORS middleware to allow extension communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to extension origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global agent instance
agent: Optional[HEBShoppingAgent] = None

@app.on_event("startup")
async def startup_event():
    """Initialize the HEB Shopping Agent with AWS Bedrock."""
    global agent
    
    try:
        print("🚀 Starting HEB Shopping Agent Server...")
        print("🔧 Initializing AWS Bedrock connection...")
        
        # Set environment variables for HEB search bypass
        os.environ['HEB_IGNORE_ROBOTS'] = 'true'
        os.environ['USE_TEST_SEARCH_DATA'] = 'true'
        print("🔓 HEB robots.txt bypass enabled for development")
        
        # Create agent with Bedrock (uses rourich profile)
        agent = create_agent_with_bedrock(profile_name='rourich', region='us-east-1')
        
        # Register workflow tools
        if hasattr(agent, 'register_workflow_tools'):
            workflow_result = agent.register_workflow_tools()
            print(f"🔧 Workflow tools registered: {workflow_result}")
        
        print("✅ Agent initialized successfully!")
        print("🌐 Server ready for extension connections")
        
    except Exception as e:
        print(f"❌ Failed to initialize agent: {str(e)}")
        print("⚠️  Server will run but AI features may not work")
        
        # Set bypass even for fallback agent
        os.environ['HEB_IGNORE_ROBOTS'] = 'true'
        os.environ['USE_TEST_SEARCH_DATA'] = 'true'
        agent = HEBShoppingAgent()  # Fallback without Bedrock
        
        # Register workflow tools for fallback agent too
        if hasattr(agent, 'register_workflow_tools'):
            workflow_result = agent.register_workflow_tools()
            print(f"🔧 Fallback workflow tools registered: {workflow_result}")

@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "running",
        "service": "HEB Shopping Agent API",
        "version": "1.0.0",
        "agent_ready": agent is not None,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    """Detailed health check for the extension."""
    return {
        "server": "healthy",
        "agent": "ready" if agent else "not_initialized",
        "aws_auth": "configured" if os.getenv('AWS_PROFILE') == 'rourich' else "not_configured",
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/search")
async def search_products(request: SearchRequest) -> Dict[str, Any]:
    """
    Search for products using AI-powered discovery.
    
    The extension calls this with a search query, and the agent
    uses AI to find and rank the best matching products.
    """
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        result = agent.search_products_by_query(
            query=request.query,
            max_pages=2
        )
        
        # Limit results for extension
        if result.get("products"):
            result["products"] = result["products"][:request.max_results]
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@app.post("/api/process-item")
async def process_item(request: ProcessItemRequest) -> Dict[str, Any]:
    """
    Process a grocery item using AI preferences and policies.
    
    The extension sends item details and available products,
    and the agent applies shopping preferences to select the best match.
    """
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        # Convert products to the format expected by the agent
        products_data = [
            {
                "id": p.id,
                "name": p.name,
                "brand": p.brand,
                "category": p.category,
                "product_url": p.product_url,
                "in_stock": p.in_stock,
                "price_info": [{"amount": p.price}] if p.price else []
            }
            for p in request.products
        ]
        
        # Create a mock grocery item for processing
        from heb_shopping_agent.models import GroceryItem
        grocery_item = GroceryItem(
            category=request.category,
            name=request.item_name,
            query=request.item_name.lower(),
            target_size=request.target_size,
            quantity=request.quantity,
            notes=request.notes
        )
        
        # Apply preferences and find best match
        if agent.session:
            enhanced_products = agent._apply_preference_notes(grocery_item, products_data)
            best_match = agent._find_best_product_match(grocery_item, enhanced_products)
            
            if best_match:
                # Check if confirmation is required
                requires_confirmation = agent._requires_confirmation(grocery_item, best_match)
                confirmation_reasons = agent._get_confirmation_reasons(grocery_item, best_match)
                
                return {
                    "status": "success",
                    "best_match": best_match,
                    "requires_confirmation": requires_confirmation,
                    "confirmation_reasons": confirmation_reasons,
                    "preference_applied": True
                }
        
        # Fallback: simple matching without preferences
        if products_data:
            return {
                "status": "success",
                "best_match": products_data[0],
                "requires_confirmation": False,
                "confirmation_reasons": [],
                "preference_applied": False
            }
        
        return {
            "status": "error",
            "error": "No suitable products found"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Item processing failed: {str(e)}")

@app.post("/api/load-plan")
async def load_shopping_plan(request: ShoppingPlanRequest) -> Dict[str, Any]:
    """
    Load a grocery plan and initialize shopping session.
    """
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        # Load the grocery plan
        load_result = agent.load_grocery_plan(request.plan_path)
        if "error" in load_result:
            raise HTTPException(status_code=400, detail=load_result["error"])
        
        # Initialize session
        session_result = agent.initialize_session(request.plan_path)
        if "error" in session_result:
            raise HTTPException(status_code=400, detail=session_result["error"])
        
        return {
            "status": "success",
            "plan_info": load_result,
            "session_info": session_result
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Plan loading failed: {str(e)}")

@app.get("/api/session/status")
async def get_session_status() -> Dict[str, Any]:
    """Get current shopping session status."""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    return agent.get_session_status()

@app.get("/api/preferences")
async def get_preferences() -> Dict[str, Any]:
    """Get current shopping preferences and policies."""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    return agent.explain_preferences_and_policies()

@app.post("/api/cart/operation")
async def cart_operation(request: CartOperationRequest) -> Dict[str, Any]:
    """
    Handle cart operations (add, update, remove).
    
    Note: This is a placeholder. The actual cart operations
    should be performed by the browser extension in the DOM.
    """
    return {
        "status": "success",
        "operation": request.operation,
        "message": "Cart operation received (extension should handle DOM manipulation)",
        "product_id": request.product_id,
        "quantity": request.quantity
    }

@app.get("/api/workflow/status")
async def get_workflow_status() -> Dict[str, Any]:
    """Get detailed workflow status."""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    return agent.get_workflow_status()

@app.post("/api/workflow/execute")
async def execute_coordinated_workflow() -> Dict[str, Any]:
    """Execute coordinated multi-step workflow."""
    print("🚀 WORKFLOW ENDPOINT CALLED!")
    print(f"📊 Agent status: {agent is not None}")
    
    if not agent:
        print("❌ Agent not initialized")
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    print("🔧 About to call agent.execute_coordinated_workflow()...")
    
    try:
        import asyncio
        import concurrent.futures
        
        # Run the potentially blocking agent method in a thread pool
        loop = asyncio.get_event_loop()
        with concurrent.futures.ThreadPoolExecutor() as executor:
            result = await loop.run_in_executor(executor, agent.execute_coordinated_workflow)
        
        print(f"✅ Workflow completed! Result keys: {list(result.keys()) if isinstance(result, dict) else type(result)}")
        return result
    except Exception as e:
        print(f"❌ Workflow failed with error: {str(e)}")
        print(f"❌ Error type: {type(e)}")
        import traceback
        print(f"❌ Full traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Workflow execution failed: {str(e)}")

@app.post("/api/workflow/create")
async def create_workflow_orchestrator(max_parallel_items: int = 5) -> Dict[str, Any]:
    """Create workflow orchestrator."""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        result = agent.create_workflow_orchestrator(max_parallel_items)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create workflow orchestrator: {str(e)}")

@app.post("/api/workflow/checkpoints")
async def get_workflow_checkpoints(include_resolved: bool = False) -> Dict[str, Any]:
    """Get workflow checkpoints."""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        result = agent.get_workflow_checkpoints(include_resolved)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get checkpoints: {str(e)}")

@app.post("/api/workflow/checkpoint/resolve")
async def resolve_workflow_checkpoint(request: CheckpointResolveRequest) -> Dict[str, Any]:
    """Resolve workflow checkpoint."""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        result = agent.resolve_workflow_checkpoint(request.checkpoint_id, request.response)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to resolve checkpoint: {str(e)}")

@app.post("/api/workflow/process-parallel")
async def process_items_parallel(request: ProcessParallelRequest) -> Dict[str, Any]:
    """Process items in parallel."""
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    try:
        result = agent.process_items_parallel(request.item_names, request.max_parallel)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Parallel processing failed: {str(e)}")

if __name__ == "__main__":
    print("🛒 HEB Shopping Agent - Local Server")
    print("=" * 50)
    print("Starting server on http://localhost:8000")
    print("API docs available at http://localhost:8000/docs")
    print("Extension can connect to this server for AI assistance")
    print()
    
    uvicorn.run(
        "server:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )