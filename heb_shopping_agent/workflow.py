"""
Multi-step workflow coordination for HEB Shopping Agent.

This module provides comprehensive workflow orchestration including:
- Item-by-item processing with state persistence
- User confirmation checkpoints
- Parallel processing capabilities for independent operations
- Error recovery and state management and recovery
"""

import asyncio
import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable, Union
from enum import Enum
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .models import (
    GroceryPlan, GroceryItem, ShoppingSession, SessionState, ProcessedItem,
    ItemStatus, ConfirmationRequest, ConfirmationResponse, ConfirmationType,
    ProductMatch, MatchingResult, CartResult
)
from .cart import CartManager, create_cart_manager
from .graphql_client import HEBGraphQLClient


class WorkflowStage(str, Enum):
    """Workflow processing stages."""
    INITIALIZATION = "initialization"
    ITEM_DISCOVERY = "item_discovery"
    MATCHING_EVALUATION = "matching_evaluation"
    USER_CONFIRMATION = "user_confirmation"
    CART_OPERATIONS = "cart_operations"
    COMPLETION = "completion"
    ERROR_RECOVERY = "error_recovery"


class WorkflowCheckpoint(str, Enum):
    """Workflow checkpoint types for user interaction."""
    SESSION_START = "session_start"
    ITEM_BATCH_COMPLETE = "item_batch_complete"
    HIGH_VALUE_CONFIRMATION = "high_value_confirmation"
    SUBSTITUTION_APPROVAL = "substitution_approval"
    CART_REVIEW = "cart_review"
    SESSION_COMPLETE = "session_complete"


class WorkflowState:
    """Manages workflow execution state and checkpoints."""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.current_stage = WorkflowStage.INITIALIZATION
        self.stage_history: List[Dict[str, Any]] = []
        self.checkpoints: List[Dict[str, Any]] = []
        self.parallel_tasks: Dict[str, Any] = {}
        self.error_recovery_attempts = 0
        self.max_recovery_attempts = 3
        self.created_at = datetime.now()
        self.last_checkpoint = datetime.now()
    
    def advance_stage(self, new_stage: WorkflowStage, metadata: Optional[Dict[str, Any]] = None):
        """Advance workflow to next stage with state tracking."""
        previous_stage = self.current_stage
        self.current_stage = new_stage
        
        stage_entry = {
            "from_stage": previous_stage,
            "to_stage": new_stage,
            "timestamp": datetime.now(),
            "metadata": metadata or {}
        }
        self.stage_history.append(stage_entry)
    
    def create_checkpoint(self, checkpoint_type: WorkflowCheckpoint, 
                         data: Dict[str, Any]) -> str:
        """Create workflow checkpoint for user interaction."""
        checkpoint_id = str(uuid.uuid4())
        checkpoint = {
            "id": checkpoint_id,
            "type": checkpoint_type,
            "stage": self.current_stage,
            "data": data,
            "created_at": datetime.now(),
            "resolved": False,
            "response": None
        }
        self.checkpoints.append(checkpoint)
        self.last_checkpoint = datetime.now()
        return checkpoint_id
    
    def resolve_checkpoint(self, checkpoint_id: str, response: Dict[str, Any]) -> bool:
        """Resolve checkpoint with user response."""
        for checkpoint in self.checkpoints:
            if checkpoint["id"] == checkpoint_id:
                checkpoint["resolved"] = True
                checkpoint["response"] = response
                checkpoint["resolved_at"] = datetime.now()
                return True
        return False
    
    def get_pending_checkpoints(self) -> List[Dict[str, Any]]:
        """Get all unresolved checkpoints."""
        return [cp for cp in self.checkpoints if not cp["resolved"]]


class WorkflowOrchestrator:
    """
    Orchestrates multi-step shopping workflows with state persistence and checkpoints.
    
    Provides:
    - Item-by-item processing with state persistence
    - User confirmation checkpoints
    - Parallel processing for independent items
    - Error recovery and retry logic
    """
    
    def __init__(self, session: ShoppingSession,
                 confirmation_handler: Optional[Callable] = None,
                 max_parallel_items: int = 2,
                 graphql_client: Optional[HEBGraphQLClient] = None):  # Added graphql_client parameter
        """
        Initialize workflow orchestrator.
        
        Args:
            session: Shopping session to orchestrate
            confirmation_handler: Optional handler for user confirmations
            max_parallel_items: Maximum items to process in parallel (default: 2 for grocery shopping)
            graphql_client: Optional HEB GraphQL client for cart operations
        """
        print(f"🏗️ [WORKFLOW] Initializing orchestrator with max_parallel_items: {max_parallel_items}")
        self.session = session
        self.workflow_state = WorkflowState(session.session_id)
        self.confirmation_handler = confirmation_handler
        self.max_parallel_items = max_parallel_items
        self.executor = ThreadPoolExecutor(max_workers=max_parallel_items)
        print(f"✅ [WORKFLOW] Created ThreadPoolExecutor with {max_parallel_items} workers")
        
        # Initialize cart manager if graphql_client is provided
        self.cart_manager = None
        if graphql_client:
            self.cart_manager = create_cart_manager(graphql_client, session.session_id)
            print(f"✅ [WORKFLOW] Initialized CartManager with session: {session.session_id}")
        else:
            print(f"⚠️ [WORKFLOW] No GraphQL client available, cart operations will be simulated")
        
        # Workflow processors for each stage
        self.stage_processors = {
            WorkflowStage.INITIALIZATION: self._process_initialization,
            WorkflowStage.ITEM_DISCOVERY: self._process_item_discovery,
            WorkflowStage.MATCHING_EVALUATION: self._process_matching_evaluation,
            WorkflowStage.USER_CONFIRMATION: self._process_user_confirmation,
            WorkflowStage.CART_OPERATIONS: self._process_cart_operations,
            WorkflowStage.COMPLETION: self._process_completion,
            WorkflowStage.ERROR_RECOVERY: self._process_error_recovery
        }
        
        # State persistence
        self.state_file = Path(f".workflow_state_{session.session_id}.json")
        self.checkpoint_interval = timedelta(minutes=2)
    
    async def execute_workflow(self) -> Dict[str, Any]:
        """
        Execute complete workflow with state persistence and checkpoints.
        
        Returns:
            Workflow execution results
        """
        print("🚀 [WORKFLOW] Starting workflow execution")
        try:
            # Load existing state if available
            print("📁 [WORKFLOW] Loading existing workflow state...")
            self._load_workflow_state()
            print(f"✅ [WORKFLOW] Current stage: {self.workflow_state.current_stage}")
            
            stage_count = 0
            max_stages = 10  # Safety limit to prevent infinite loops
            
            # Execute workflow stages
            while self.workflow_state.current_stage != WorkflowStage.COMPLETION:
                stage_count += 1
                current_stage = self.workflow_state.current_stage
                
                print(f"🔄 [WORKFLOW] Processing stage {stage_count}/{max_stages}: {current_stage}")
                
                if stage_count > max_stages:
                    print(f"❌ [WORKFLOW] Maximum stage limit reached ({max_stages}), aborting")
                    raise ValueError(f"Workflow exceeded maximum stages ({max_stages})")
                
                stage_processor = self.stage_processors.get(current_stage)
                
                if not stage_processor:
                    print(f"❌ [WORKFLOW] No processor found for stage: {current_stage}")
                    raise ValueError(f"No processor for stage: {current_stage}")
                
                print(f"🎯 [WORKFLOW] Executing stage processor: {stage_processor.__name__}")
                
                # Process current stage
                stage_result = await stage_processor()
                
                print(f"📊 [WORKFLOW] Stage result: {list(stage_result.keys()) if isinstance(stage_result, dict) else type(stage_result)}")
                print(f"📊 [WORKFLOW] Stage success: {stage_result.get('success', 'unknown')}")
                print(f"📊 [WORKFLOW] Stage error: {stage_result.get('error', 'none')}")
                print(f"📊 [WORKFLOW] Checkpoint required: {stage_result.get('checkpoint_required', False)}")
                print(f"📊 [WORKFLOW] Next stage: {stage_result.get('next_stage', 'none')}")
                
                # Handle stage result
                if stage_result.get("error"):
                    print(f"❌ [WORKFLOW] Stage error detected, handling...")
                    # await self._handle_stage_error(stage_result)
                elif stage_result.get("checkpoint_required"):
                    print(f"⏸️ [WORKFLOW] Checkpoint required, handling...")
                    # await self._handle_checkpoint(stage_result)
                else:
                    # Advance to next stage
                    next_stage = stage_result.get("next_stage")
                    if next_stage:
                        print(f"➡️ [WORKFLOW] Advancing to next stage: {next_stage}")
                        self.workflow_state.advance_stage(next_stage, stage_result.get("metadata"))
                        print(f"✅ [WORKFLOW] Successfully advanced to: {self.workflow_state.current_stage}")
                    else:
                        print(f"⚠️ [WORKFLOW] No next_stage specified in result, staying at: {current_stage}")
                        # If no next stage specified but no error, assume completion
                        print(f"🏁 [WORKFLOW] Assuming completion, advancing to COMPLETION stage")
                        self.workflow_state.advance_stage(WorkflowStage.COMPLETION)
                
                # Save state after each stage
                print(f"💾 [WORKFLOW] Saving workflow state...")
                self._save_workflow_state()
                
                # Persist state periodically
                self._save_workflow_state()
            
            # Generate final results
            return await self._generate_workflow_results()
            
        except Exception as e:
            return await self._handle_workflow_error(e)
        finally:
            self.executor.shutdown(wait=True)
            self._cleanup_workflow_state()
    
    async def process_items_parallel(self, items: List[GroceryItem], 
                                   processor_func: Callable) -> List[Dict[str, Any]]:
        """
        Process multiple items in parallel with controlled concurrency.
        
        Args:
            items: List of grocery items to process
            processor_func: Function to process each item
            
        Returns:
            List of processing results
        """
        print(f"⚙️ [WORKFLOW-PARALLEL] Starting parallel processing...")
        print(f"📊 [WORKFLOW-PARALLEL] Total items: {len(items)}")
        print(f"📊 [WORKFLOW-PARALLEL] Max parallel: {self.max_parallel_items}")
        
        # Group items into batches for parallel processing
        batch_size = min(self.max_parallel_items, len(items))
        print(f"📊 [WORKFLOW-PARALLEL] Batch size: {batch_size}")
        print(f"📊 [WORKFLOW-PARALLEL] Number of batches: {(len(items) + batch_size - 1) // batch_size}")
        
        results = []
        
        for i in range(0, len(items), batch_size):
            batch = items[i:i + batch_size]
            batch_number = (i // batch_size) + 1
            total_batches = (len(items) + batch_size - 1) // batch_size
            
            print(f"🔄 [WORKFLOW-PARALLEL] Processing batch {batch_number}/{total_batches} ({len(batch)} items)")
            
            batch_futures = []
            
            # Submit batch for parallel processing
            for item in batch:
                print(f"🚀 [WORKFLOW-PARALLEL] Starting: {item.name}")
                print(f"🧵 [WORKFLOW-PARALLEL] ThreadPoolExecutor stats - workers: {self.executor._max_workers}")
                future = self.executor.submit(processor_func, item)
                batch_futures.append((item, future))
                
                # Track parallel task
                task_id = str(uuid.uuid4())
                self.workflow_state.parallel_tasks[task_id] = {
                    "item_name": item.name,
                    "started_at": datetime.now(),
                    "status": "running"
                }
            
            # Collect results from batch
            batch_results = []
            for item, future in batch_futures:
                item_start = datetime.now()
                try:
                    print(f"⏳ [WORKFLOW-PARALLEL] Waiting for result: {item.name}")
                    result = future.result(timeout=30)  # 30 second timeout per item
                    result["item_name"] = item.name
                    batch_results.append(result)
                    item_time = (datetime.now() - item_start).total_seconds()
                    print(f"✅ [WORKFLOW-PARALLEL] Completed: {item.name} in {item_time:.2f}s")
                except TimeoutError as e:
                    item_time = (datetime.now() - item_start).total_seconds()
                    error_result = {
                        "item_name": item.name,
                        "error": f"Timeout after {item_time:.2f}s: {str(e)}",
                        "status": "timeout"
                    }
                    batch_results.append(error_result)
                    print(f"⏰ [WORKFLOW-PARALLEL] Timeout: {item.name} after {item_time:.2f}s")
                except Exception as e:
                    item_time = (datetime.now() - item_start).total_seconds()
                    error_result = {
                        "item_name": item.name,
                        "error": f"Exception after {item_time:.2f}s: {str(e)}",
                        "status": "failed"
                    }
                    batch_results.append(error_result)
                    print(f"❌ [WORKFLOW-PARALLEL] Failed: {item.name} after {item_time:.2f}s - {str(e)}")
            
            results.extend(batch_results)
            print(f"📊 [WORKFLOW-PARALLEL] Batch {batch_number} complete: {len([r for r in batch_results if not r.get('error')])} success, {len([r for r in batch_results if r.get('error')])} failed")
            
            # Add delay between batches to avoid rate limiting
            if i + batch_size < len(items):  # Not the last batch
                print(f"⏱️ [WORKFLOW-PARALLEL] Waiting 2 seconds before next batch...")
                await asyncio.sleep(2)  # 2 second delay between batches
            print(f"✅ [WORKFLOW-PARALLEL] Wait complete, starting batch {batch_number + 1}")            
            # Create checkpoint after each batch
            if len(batch_results) > 0:
                checkpoint_id = self.workflow_state.create_checkpoint(
                    WorkflowCheckpoint.ITEM_BATCH_COMPLETE,
                    {
                        "batch_size": len(batch_results),
                        "successful_items": len([r for r in batch_results if not r.get("error")]),
                        "failed_items": len([r for r in batch_results if r.get("error")]),
                        "total_processed": len(results),
                        "remaining_items": len(items) - len(results)
                    }
                )
                
                # Wait for checkpoint resolution if handler available
                # if self.confirmation_handler:
                #     await self._wait_for_checkpoint_resolution(checkpoint_id)
        
        return results
    
    async def _process_initialization(self) -> Dict[str, Any]:
        """Process workflow initialization stage."""
        print("📝 [WORKFLOW-INIT] Starting initialization stage...")
        
        try:
            # Validate session and plan
            print(f"📋 [WORKFLOW-INIT] Validating session and plan...")
            print(f"📊 [WORKFLOW-INIT] Session exists: {self.session is not None}")
            print(f"📊 [WORKFLOW-INIT] Plan exists: {self.session.plan is not None if self.session else False}")
            
            if not self.session.plan or not self.session.plan.items:
                print("❌ [WORKFLOW-INIT] Invalid grocery plan - no items found")
                return {
                    "error": "Invalid grocery plan - no items found",
                    "next_stage": WorkflowStage.ERROR_RECOVERY
                }
            
            item_count = len(self.session.plan.items)
            print(f"✅ [WORKFLOW-INIT] Found {item_count} items in plan")
            
            # Initialize session state
            print(f"🔄 [WORKFLOW-INIT] Initializing session state...")
            self.session.state.total_items = item_count
            self.session.state.session_start_time = datetime.now()
            print(f"✅ [WORKFLOW-INIT] Session state initialized")
            
            # Create session start checkpoint
            print(f"📝 [WORKFLOW-INIT] Creating session start checkpoint...")
            checkpoint_id = self.workflow_state.create_checkpoint(
                WorkflowCheckpoint.SESSION_START,
                {
                    "total_items": self.session.state.total_items,
                    "plan_name": getattr(self.session.plan, 'name', 'Unnamed Plan'),
                    "estimated_duration_minutes": max(5, self.session.state.total_items * 0.33)  # 20 seconds per item estimate, minimum 5 minutes
                }
            )
            print(f"✅ [WORKFLOW-INIT] Checkpoint created: {checkpoint_id}")
            
            result = {
                "success": True,
                "next_stage": WorkflowStage.ITEM_DISCOVERY,
                "checkpoint_required": False,  # Auto-approve initialization
                "checkpoint_id": checkpoint_id,
                "metadata": {
                    "items_to_process": self.session.state.total_items,
                    "initialization_time": datetime.now()
                }
            }
            
            print(f"✅ [WORKFLOW-INIT] Initialization complete, advancing to ITEM_DISCOVERY")
            return result
            
        except Exception as e:
            print(f"❌ [WORKFLOW-INIT] Initialization failed: {str(e)}")
            import traceback
            print(f"❌ [WORKFLOW-INIT] Full traceback:")
            traceback.print_exc()
            return {
                "error": f"Initialization failed: {str(e)}",
                "next_stage": WorkflowStage.ERROR_RECOVERY
            }
    
    async def _process_item_discovery(self) -> Dict[str, Any]:
        """Process item discovery stage with parallel processing."""
        print("🔍 [WORKFLOW-DISCOVERY] Starting item discovery stage...")
        
        try:
            # Get items that need discovery
            print("📋 [WORKFLOW-DISCOVERY] Finding items that need discovery...")
            pending_items = [
                item for item in self.session.plan.items
                if not any(p.item.name == item.name for p in self.session.state.processed_items)
            ]
            
            print(f"📊 [WORKFLOW-DISCOVERY] Found {len(pending_items)} items needing discovery")
            print(f"📊 [WORKFLOW-DISCOVERY] Total plan items: {len(self.session.plan.items)}")
            print(f"📊 [WORKFLOW-DISCOVERY] Already processed: {len(self.session.state.processed_items)}")
            
            if not pending_items:
                print("✅ [WORKFLOW-DISCOVERY] No items need discovery, advancing to MATCHING_EVALUATION")
                return {
                    "success": True,
                    "next_stage": WorkflowStage.MATCHING_EVALUATION,
                    "metadata": {"discovery_complete": True}
                }
            
            # Process items in parallel
            print(f"🔄 [WORKFLOW-DISCOVERY] Processing {len(pending_items)} items in parallel...")
            discovery_results = await self.process_items_parallel(
                pending_items, 
                self._discover_single_item
            )
            
            # Update session state with discovery results
            for result in discovery_results:
                if result.get("processed_item"):
                    self.session.state.processed_items.append(result["processed_item"])
            
            return {
                "success": True,
                "next_stage": WorkflowStage.MATCHING_EVALUATION,
                "metadata": {
                    "discovered_items": len(discovery_results),
                    "successful_discoveries": len([r for r in discovery_results if not r.get("error")])
                }
            }
            
        except Exception as e:
            return {
                "error": f"Item discovery failed: {str(e)}",
                "next_stage": WorkflowStage.ERROR_RECOVERY
            }
    
    def _discover_single_item(self, item: GroceryItem) -> Dict[str, Any]:
        """Discover products for a single grocery item."""
        start_time = datetime.now()
        print(f"🔍 [ITEM-DISCOVERY] Starting discovery for: {item.name}")
        print(f"📊 [ITEM-DISCOVERY] Item details - category: {item.category}, quantity: {item.quantity}, query: {item.query}")
        
        try:
            # Simulate some processing time to test threading
            import time
            import random
            processing_time = random.uniform(0.5, 2.0)  # Random delay between 0.5-2 seconds
            print(f"⏱️ [ITEM-DISCOVERY] Simulating {processing_time:.2f}s processing for: {item.name}")
            
            time.sleep(processing_time)
            
            # This would integrate with the actual product discovery system
            # For now, create a placeholder processed item
            processed_item = ProcessedItem(
                item=item,
                status=ItemStatus.SEARCHING,
                timestamp=datetime.now()
            )
            
            end_time = datetime.now()
            total_time = (end_time - start_time).total_seconds()
            print(f"✅ [ITEM-DISCOVERY] Completed discovery for: {item.name} in {total_time:.2f}s")
            
            return {
                "success": True,
                "processed_item": processed_item,
                "item_name": item.name,
                "processing_time": total_time
            }
            
        except Exception as e:
            end_time = datetime.now()
            total_time = (end_time - start_time).total_seconds()
            print(f"❌ [ITEM-DISCOVERY] Failed discovery for: {item.name} after {total_time:.2f}s - {str(e)}")
            import traceback
            traceback.print_exc()
            
            return {
                "error": str(e),
                "item_name": item.name,
                "processing_time": total_time
            }
    
    async def _process_matching_evaluation(self) -> Dict[str, Any]:
        """Process product matching evaluation stage."""
        try:
            # Get items that need matching evaluation
            items_to_evaluate = [
                p for p in self.session.state.processed_items
                if p.status == ItemStatus.SEARCHING
            ]
            
            if not items_to_evaluate:
                return {
                    "success": True,
                    "next_stage": WorkflowStage.USER_CONFIRMATION,
                    "metadata": {"matching_complete": True}
                }
            
            # Evaluate matches for each item
            evaluation_results = []
            for processed_item in items_to_evaluate:
                result = self._evaluate_item_matches(processed_item)
                evaluation_results.append(result)
                
                # Update item status based on evaluation
                if result.get("requires_confirmation"):
                    processed_item.status = ItemStatus.MATCHED
                    # Create confirmation request
                    confirmation_request = ConfirmationRequest(
                        type=result.get("confirmation_type", ConfirmationType.SUBSTITUTION),
                        item=processed_item.item,
                        proposed_match=result.get("best_match"),
                        reason=result.get("confirmation_reason", "Manual review required")
                    )
                    processed_item.confirmation_request = confirmation_request
                else:
                    processed_item.status = ItemStatus.CONFIRMED
            
            return {
                "success": True,
                "next_stage": WorkflowStage.USER_CONFIRMATION,
                "metadata": {
                    "evaluated_items": len(evaluation_results),
                    "items_requiring_confirmation": len([r for r in evaluation_results if r.get("requires_confirmation")])
                }
            }
            
        except Exception as e:
            return {
                "error": f"Matching evaluation failed: {str(e)}",
                "next_stage": WorkflowStage.ERROR_RECOVERY
            }
    
    def _evaluate_item_matches(self, processed_item: ProcessedItem) -> Dict[str, Any]:
        """Evaluate product matches for a single item."""
        # Placeholder implementation - would integrate with actual matching logic
        return {
            "success": True,
            "requires_confirmation": False,  # Simplified for now
            "best_match": None,
            "item_name": processed_item.item.name
        }
    
    async def _process_user_confirmation(self) -> Dict[str, Any]:
        """Process user confirmation stage."""
        try:
            # Get items requiring confirmation
            items_needing_confirmation = [
                p for p in self.session.state.processed_items
                if p.status == ItemStatus.MATCHED and p.confirmation_request
            ]
            
            if not items_needing_confirmation:
                return {
                    "success": True,
                    "next_stage": WorkflowStage.CART_OPERATIONS,
                    "metadata": {"confirmations_complete": True}
                }
            
            # Group confirmations by type for batch processing
            confirmation_groups = {}
            for processed_item in items_needing_confirmation:
                conf_type = processed_item.confirmation_request.type
                if conf_type not in confirmation_groups:
                    confirmation_groups[conf_type] = []
                confirmation_groups[conf_type].append(processed_item)
            
            # Process each confirmation group
            for conf_type, items in confirmation_groups.items():
                checkpoint_id = self.workflow_state.create_checkpoint(
                    WorkflowCheckpoint.SUBSTITUTION_APPROVAL if conf_type == ConfirmationType.SUBSTITUTION 
                    else WorkflowCheckpoint.HIGH_VALUE_CONFIRMATION,
                    {
                        "confirmation_type": conf_type,
                        "items_count": len(items),
                        "items": [{"name": item.item.name, "reason": item.confirmation_request.reason} for item in items]
                    }
                )
                
                # Wait for confirmation if handler available
                if self.confirmation_handler:
                    await self._wait_for_checkpoint_resolution(checkpoint_id)
                    
                    # Process confirmation responses
                    checkpoint = next((cp for cp in self.workflow_state.checkpoints if cp["id"] == checkpoint_id), None)
                    if checkpoint and checkpoint.get("response"):
                        self._apply_confirmation_responses(items, checkpoint["response"])
            
            return {
                "success": True,
                "next_stage": WorkflowStage.CART_OPERATIONS,
                "metadata": {
                    "confirmation_groups_processed": len(confirmation_groups)
                }
            }
            
        except Exception as e:
            return {
                "error": f"User confirmation failed: {str(e)}",
                "next_stage": WorkflowStage.ERROR_RECOVERY
            }
    
    def _apply_confirmation_responses(self, items: List[ProcessedItem], 
                                   responses: Dict[str, Any]):
        """Apply user confirmation responses to processed items."""
        # Simplified implementation - would handle actual confirmation logic
        for item in items:
            item.status = ItemStatus.CONFIRMED
            item.confirmation_response = ConfirmationResponse(
                approved=responses.get("approved", True),
                timestamp=datetime.now()
            )
    
    async def _process_cart_operations(self) -> Dict[str, Any]:
        """Process cart operations stage."""
        try:
            # Get confirmed items ready for cart
            items_for_cart = [
                p for p in self.session.state.processed_items
                if p.status == ItemStatus.CONFIRMED
            ]
            
            if not items_for_cart:
                return {
                    "success": True,
                    "next_stage": WorkflowStage.COMPLETION,
                    "metadata": {"no_cart_operations_needed": True}
                }
            
            # Process cart operations in parallel (with smaller batch size for cart operations)
            cart_batch_size = min(3, len(items_for_cart))  # Smaller batches for cart operations
            cart_results = []
            
            for i in range(0, len(items_for_cart), cart_batch_size):
                batch = items_for_cart[i:i + cart_batch_size]
                
                for processed_item in batch:
                    result = self._add_item_to_cart(processed_item)
                    cart_results.append(result)
                    
                    # Update item status based on cart result
                    if result.get("success"):
                        processed_item.status = ItemStatus.ADDED_TO_CART
                        processed_item.cart_result = CartResult(
                            success=True,
                            cart_item_id=result.get("cart_item_id"),
                            timestamp=datetime.now()
                        )
                    else:
                        processed_item.status = ItemStatus.FAILED
                        processed_item.error_message = result.get("error")
            
            # Create cart review checkpoint
            checkpoint_id = self.workflow_state.create_checkpoint(
                WorkflowCheckpoint.CART_REVIEW,
                {
                    "items_added": len([r for r in cart_results if r.get("success")]),
                    "items_failed": len([r for r in cart_results if not r.get("success")]),
                    "total_items": len(cart_results)
                }
            )
            
            return {
                "success": True,
                "next_stage": WorkflowStage.COMPLETION,
                "checkpoint_required": True,
                "checkpoint_id": checkpoint_id,
                "metadata": {
                    "cart_operations_completed": len(cart_results)
                }
            }
            
        except Exception as e:
            return {
                "error": f"Cart operations failed: {str(e)}",
                "next_stage": WorkflowStage.ERROR_RECOVERY
            }
    
    def _add_item_to_cart(self, processed_item: ProcessedItem) -> Dict[str, Any]:
        """Add single item to cart using real CartManager."""
        start_time = datetime.now()
        item_name = processed_item.item.name
        
        print(f"🛒 [CART-ADD] Starting cart add for: {item_name}")
        
        try:
            # Check if we have a real cart manager
            if not self.cart_manager:
                print(f"⚠️ [CART-ADD] No CartManager available, simulating add for: {item_name}")
                return {
                    "success": True,
                    "cart_item_id": f"simulated_{str(uuid.uuid4())}",
                    "item_name": item_name,
                    "simulated": True,
                    "message": "Cart operation simulated - no GraphQL client available"
                }
            
            # Extract product information from processed item
            # In a real implementation, this would come from the matching result
            # For now, we'll need to handle the case where we don't have product details
            if not hasattr(processed_item, 'matching_result') or not processed_item.matching_result:
                print(f"⚠️ [CART-ADD] No matching result found for: {item_name}, cannot add to cart")
                return {
                    "success": False,
                    "error": "No product match found - cannot add to cart",
                    "item_name": item_name
                }
            
            # Extract product and SKU information from matching result
            # This assumes the matching_result has a best_match with product details
            best_match = getattr(processed_item.matching_result, 'best_match', None)
            if not best_match:
                print(f"⚠️ [CART-ADD] No best match in matching result for: {item_name}")
                return {
                    "success": False,
                    "error": "No best product match found - cannot add to cart",
                    "item_name": item_name
                }
            
            # Extract required cart parameters
            product_id = getattr(best_match.product, 'id', None) if hasattr(best_match, 'product') else None
            sku_id = getattr(best_match.sku, 'id', None) if hasattr(best_match, 'sku') else None
            quantity = processed_item.item.quantity if processed_item.item.quantity else 1
            
            if not product_id or not sku_id:
                print(f"⚠️ [CART-ADD] Missing product_id ({product_id}) or sku_id ({sku_id}) for: {item_name}")
                return {
                    "success": False,
                    "error": f"Missing required product information (product_id: {product_id}, sku_id: {sku_id})",
                    "item_name": item_name
                }
            
            print(f"🛒 [CART-ADD] Adding to cart: {item_name} (product: {product_id}, sku: {sku_id}, qty: {quantity})")
            
            # Use CartManager to add item to cart
            cart_result = self.cart_manager.add_to_cart(
                product_id=product_id,
                sku_id=sku_id,
                quantity=quantity,
                product_name=item_name
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            if cart_result.success:
                print(f"✅ [CART-ADD] Successfully added to cart: {item_name} in {processing_time:.2f}s")
                return {
                    "success": True,
                    "cart_item_id": cart_result.cart_item_id,
                    "item_name": item_name,
                    "processing_time": processing_time,
                    "cart_summary": cart_result.cart_summary
                }
            else:
                print(f"❌ [CART-ADD] Failed to add to cart: {item_name} - {cart_result.error}")
                return {
                    "success": False,
                    "error": cart_result.error,
                    "item_name": item_name,
                    "processing_time": processing_time
                }
                
        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            error_msg = f"Cart add exception for {item_name}: {str(e)}"
            print(f"❌ [CART-ADD] {error_msg}")
            import traceback
            traceback.print_exc()
            
            return {
                "success": False,
                "error": error_msg,
                "item_name": item_name,
                "processing_time": processing_time
            }
    
    async def _process_completion(self) -> Dict[str, Any]:
        """Process workflow completion stage."""
        try:
            print("🏁 [WORKFLOW-COMPLETION] Starting completion stage...")
            
            # Export discovered products to JSON file FIRST (most important)
            print("📄 [WORKFLOW-COMPLETION] Exporting discovered products...")
            await self._export_discovered_products()
            
            # Try to update session progress (optional)
            try:
                print("📊 [WORKFLOW-COMPLETION] Updating session progress...")
                self.session.update_progress()
                print("✅ [WORKFLOW-COMPLETION] Session progress updated")
            except Exception as e:
                print(f"⚠️ [WORKFLOW-COMPLETION] Session progress update failed (non-critical): {str(e)}")
            
            # Create completion checkpoint
            checkpoint_id = self.workflow_state.create_checkpoint(
                WorkflowCheckpoint.SESSION_COMPLETE,
                {
                    "total_items": getattr(self.session.state, 'total_items', 0),
                    "completed_items": getattr(self.session.state, 'completed_items', 0),
                    "failed_items": getattr(self.session.state, 'failed_items', 0),
                    "completion_rate": 100.0,  # Assume 100% for now since we processed all items
                    "session_duration_minutes": (datetime.now() - self.workflow_state.created_at).total_seconds() / 60
                }
            )
            
            print("✅ [WORKFLOW-COMPLETION] Completion stage finished successfully")
            
            return {
                "success": True,
                "workflow_complete": True,
                "checkpoint_id": checkpoint_id,
                "metadata": {
                    "completion_time": datetime.now(),
                    "total_checkpoints": len(self.workflow_state.checkpoints),
                    "products_exported": True
                }
            }
            
        except Exception as e:
            print(f"❌ [WORKFLOW-COMPLETION] Completion processing failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "error": f"Completion processing failed: {str(e)}",
                "next_stage": WorkflowStage.ERROR_RECOVERY
            }
    
    async def _export_discovered_products(self):
        """Export discovered products and LLM results to JSON file."""
        try:
            print("📄 [EXPORT] Starting product export...")
            
            export_data = {
                "session_id": self.session.session_id,
                "export_timestamp": datetime.now().isoformat(),
                "workflow_summary": {
                    "total_items_requested": len(self.session.plan.items),
                    "items_processed": len(self.session.state.processed_items),
                    "processing_duration_minutes": (datetime.now() - self.workflow_state.created_at).total_seconds() / 60
                },
                "original_grocery_list": [
                    {
                        "name": item.name,
                        "category": item.category,
                        "quantity": item.quantity,
                        "target_size": getattr(item, 'target_size', None),
                        "query": getattr(item, 'query', None)
                    }
                    for item in self.session.plan.items
                ],
                "discovered_products": [],
                "llm_responses": [],
                "processing_results": []
            }
            
            print(f"📊 [EXPORT] Processing {len(self.session.state.processed_items)} processed items...")
            
            # Extract discovered products and LLM responses
            for processed_item in self.session.state.processed_items:
                try:
                    item_data = {
                        "original_item": {
                            "name": processed_item.item.name,
                            "category": processed_item.item.category,
                            "quantity": processed_item.item.quantity,
                            "query": getattr(processed_item.item, 'query', None)
                        },
                        "status": processed_item.status.value if hasattr(processed_item.status, 'value') else str(processed_item.status),
                        "timestamp": processed_item.timestamp.isoformat(),
                        "discovered_products": [],
                        "llm_analysis": None,
                        "matching_result": None,
                        "error_message": getattr(processed_item, 'error_message', None)
                    }
                    
                    # Add discovered products if they exist
                    if hasattr(processed_item, 'products') and processed_item.products:
                        for product in processed_item.products:
                            product_data = {
                                "name": getattr(product, 'name', 'Unknown'),
                                "price": getattr(product, 'price', None),
                                "sku": getattr(product, 'sku', None),
                                "brand": getattr(product, 'brand', None),
                                "size": getattr(product, 'size', None),
                                "description": getattr(product, 'description', None),
                                "availability": getattr(product, 'availability', None),
                                "match_score": getattr(product, 'match_score', None)
                            }
                            item_data["discovered_products"].append(product_data)
                    
                    # Add LLM analysis if it exists
                    if hasattr(processed_item, 'llm_analysis'):
                        item_data["llm_analysis"] = processed_item.llm_analysis
                    
                    # Add matching result if it exists
                    if hasattr(processed_item, 'matching_result'):
                        item_data["matching_result"] = str(processed_item.matching_result)
                    
                    export_data["discovered_products"].append(item_data)
                    
                except Exception as item_error:
                    print(f"⚠️ [EXPORT] Error processing item {getattr(processed_item, 'item', {}).get('name', 'unknown')}: {str(item_error)}")
                    # Add a basic error entry
                    export_data["discovered_products"].append({
                        "original_item": {"name": "ERROR_PROCESSING_ITEM", "error": str(item_error)},
                        "status": "error",
                        "timestamp": datetime.now().isoformat(),
                        "error_message": str(item_error)
                    })
            
            # Add any LLM responses from the workflow
            if hasattr(self.workflow_state, 'llm_responses'):
                export_data["llm_responses"] = self.workflow_state.llm_responses
            
            # Add processing results from parallel tasks
            export_data["processing_results"] = list(self.workflow_state.parallel_tasks.values())
            
            # Write to file
            export_filename = f"discovered_products_{self.session.session_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            export_path = Path(export_filename)
            
            print(f"📝 [EXPORT] Writing to file: {export_filename}")
            
            with open(export_path, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)
                f.flush()  # Ensure data is written
            
            print(f"📄 [WORKFLOW] Exported discovered products to: {export_filename}")
            print(f"📊 [WORKFLOW] Export summary: {len(export_data['discovered_products'])} items processed")
            print(f"📊 [WORKFLOW] Original grocery list: {len(export_data['original_grocery_list'])} items")
            print(f"📊 [WORKFLOW] Processing results: {len(export_data['processing_results'])} parallel tasks")
            
        except Exception as e:
            print(f"❌ [WORKFLOW] Failed to export discovered products: {str(e)}")
            import traceback
            print(f"❌ [WORKFLOW] Full export error traceback:")
            traceback.print_exc()
            
            # Try to create a minimal export with just basic info
            try:
                minimal_export = {
                    "session_id": self.session.session_id,
                    "export_timestamp": datetime.now().isoformat(),
                    "error": str(e),
                    "original_grocery_list": [item.name for item in self.session.plan.items] if self.session.plan.items else [],
                    "processed_items_count": len(self.session.state.processed_items)
                }
                minimal_filename = f"minimal_export_{self.session.session_id}.json"
                with open(minimal_filename, 'w') as f:
                    json.dump(minimal_export, f, indent=2, default=str)
                print(f"📄 [WORKFLOW] Created minimal export: {minimal_filename}")
            except Exception as minimal_error:
                print(f"❌ [WORKFLOW] Even minimal export failed: {str(minimal_error)}")
    
    async def _process_error_recovery(self) -> Dict[str, Any]:
        """Process error recovery stage."""
        try:
            self.workflow_state.error_recovery_attempts += 1
            
            if self.workflow_state.error_recovery_attempts > self.workflow_state.max_recovery_attempts:
                return {
                    "error": "Maximum recovery attempts exceeded",
                    "workflow_failed": True
                }
            
            # Implement recovery logic based on current stage
            # For now, just advance to completion with partial results
            return {
                "success": True,
                "next_stage": WorkflowStage.COMPLETION,
                "metadata": {
                    "recovery_attempt": self.workflow_state.error_recovery_attempts,
                    "partial_completion": True
                }
            }
            
        except Exception as e:
            return {
                "error": f"Error recovery failed: {str(e)}",
                "workflow_failed": True
            }
    
    async def _handle_stage_error(self, stage_result: Dict[str, Any]):
        """Handle stage processing error."""
        error_msg = stage_result.get("error", "Unknown stage error")
        next_stage = stage_result.get("next_stage", WorkflowStage.ERROR_RECOVERY)
        
        self.workflow_state.advance_stage(next_stage, {
            "error": error_msg,
            "recovery_triggered": True
        })
    
    async def _handle_checkpoint(self, stage_result: Dict[str, Any]):
        """Handle checkpoint requirement."""
        checkpoint_id = stage_result.get("checkpoint_id")
        
        if checkpoint_id and self.confirmation_handler:
            await self._wait_for_checkpoint_resolution(checkpoint_id)
    
    async def _wait_for_checkpoint_resolution(self, checkpoint_id: str, 
                                           timeout_minutes: int = 10):
        """Wait for checkpoint resolution with timeout."""
        timeout_time = datetime.now() + timedelta(minutes=timeout_minutes)
        
        while datetime.now() < timeout_time:
            checkpoint = next((cp for cp in self.workflow_state.checkpoints if cp["id"] == checkpoint_id), None)
            
            if checkpoint and checkpoint.get("resolved"):
                return checkpoint["response"]
            
            await asyncio.sleep(1)  # Check every second
        
        # Timeout - auto-resolve with default response
        self.workflow_state.resolve_checkpoint(checkpoint_id, {"approved": True, "timeout": True})
        return {"approved": True, "timeout": True}
    
    async def _generate_workflow_results(self) -> Dict[str, Any]:
        """Generate comprehensive workflow results."""
        return {
            "session_id": self.session.session_id,
            "workflow_state": {
                "current_stage": self.workflow_state.current_stage,
                "total_stages": len(self.workflow_state.stage_history),
                "total_checkpoints": len(self.workflow_state.checkpoints),
                "error_recovery_attempts": self.workflow_state.error_recovery_attempts
            },
            "session_summary": {
                "total_items": self.session.state.total_items,
                "completed_items": self.session.state.completed_items,
                "failed_items": self.session.state.failed_items,
                "completion_rate": (self.session.state.completed_items / self.session.state.total_items * 100) if self.session.state.total_items > 0 else 0
            },
            "processing_summary": {
                "parallel_tasks_executed": len(self.workflow_state.parallel_tasks),
                "checkpoints_created": len(self.workflow_state.checkpoints),
                "user_interactions": len([cp for cp in self.workflow_state.checkpoints if cp["resolved"]])
            },
            "execution_time": {
                "total_duration_minutes": (datetime.now() - self.workflow_state.created_at).total_seconds() / 60,
                "last_checkpoint_age_minutes": (datetime.now() - self.workflow_state.last_checkpoint).total_seconds() / 60
            }
        }
    
    async def _handle_workflow_error(self, error: Exception) -> Dict[str, Any]:
        """Handle workflow-level error."""
        return {
            "error": f"Workflow execution failed: {str(error)}",
            "session_id": self.session.session_id,
            "workflow_state": self.workflow_state.current_stage,
            "partial_results": await self._generate_workflow_results()
        }
    
    def _save_workflow_state(self):
        """Save workflow state to disk for persistence."""
        try:
            # Recursive function to ensure all objects are serializable
            def make_serializable(obj):
                if obj is None:
                    return None
                elif isinstance(obj, (str, int, float, bool)):
                    return obj
                elif isinstance(obj, datetime):
                    return obj.isoformat()
                elif isinstance(obj, Enum):
                    return obj.value
                elif isinstance(obj, dict):
                    return {k: make_serializable(v) for k, v in obj.items()}
                elif isinstance(obj, (list, tuple)):
                    return [make_serializable(item) for item in obj]
                else:
                    return str(obj)
            
            # Build state data with recursive serialization
            state_data = {
                "session_id": self.workflow_state.session_id,
                "current_stage": self.workflow_state.current_stage.value,  # Use enum value
                "stage_history": make_serializable(self.workflow_state.stage_history),
                "checkpoints": make_serializable(self.workflow_state.checkpoints),
                "parallel_tasks": make_serializable(self.workflow_state.parallel_tasks),
                "error_recovery_attempts": self.workflow_state.error_recovery_attempts,
                "created_at": self.workflow_state.created_at.isoformat(),
                "last_checkpoint": self.workflow_state.last_checkpoint.isoformat()
            }
            
            # Write with explicit flushing
            with open(self.state_file, 'w') as f:
                json.dump(state_data, f, indent=2, default=str)
                f.flush()  # Ensure data is written to disk
                
            print(f"✅ [WORKFLOW] Saved workflow state to {self.state_file}")
                
        except Exception as e:
            print(f"❌ [WORKFLOW] Failed to save workflow state: {str(e)}")
            print(f"❌ [WORKFLOW] State file: {self.state_file}")
            import traceback
            traceback.print_exc()
    
    def _load_workflow_state(self):
        """Load workflow state from disk if available."""
        try:
            if self.state_file.exists():
                with open(self.state_file, 'r') as f:
                    state_data = json.load(f)
                
                # Restore workflow state with validation
                current_stage_str = state_data.get("current_stage", "initialization")
                print(f"🔧 [WORKFLOW] Loading stage: '{current_stage_str}'")
                
                # Validate the stage string and convert
                try:
                    self.workflow_state.current_stage = WorkflowStage(current_stage_str)
                    print(f"✅ [WORKFLOW] Successfully loaded stage: {self.workflow_state.current_stage}")
                except ValueError as e:
                    print(f"❌ [WORKFLOW] Invalid stage '{current_stage_str}', defaulting to INITIALIZATION")
                    self.workflow_state.current_stage = WorkflowStage.INITIALIZATION
                
                self.workflow_state.stage_history = state_data.get("stage_history", [])
                self.workflow_state.checkpoints = state_data.get("checkpoints", [])
                self.workflow_state.parallel_tasks = state_data.get("parallel_tasks", {})
                self.workflow_state.error_recovery_attempts = state_data.get("error_recovery_attempts", 0)
                
                # Parse timestamps
                if state_data.get("created_at"):
                    self.workflow_state.created_at = datetime.fromisoformat(state_data["created_at"])
                if state_data.get("last_checkpoint"):
                    self.workflow_state.last_checkpoint = datetime.fromisoformat(state_data["last_checkpoint"])
                
        except Exception as e:
            print(f"Failed to load workflow state: {str(e)}")
            # Reset to default state on any load error
            self.workflow_state.current_stage = WorkflowStage.INITIALIZATION
    
    def _cleanup_workflow_state(self):
        """Clean up workflow state file after completion."""
        try:
            if self.state_file.exists():
                self.state_file.unlink()
        except Exception as e:
            print(f"Failed to cleanup workflow state: {str(e)}")


def create_workflow_orchestrator(session: ShoppingSession, 
                               confirmation_handler: Optional[Callable] = None,
                               max_parallel_items: int = 2,
                               graphql_client: Optional[HEBGraphQLClient] = None) -> WorkflowOrchestrator:  # Reduced from 5 to 2
    """
    Create workflow orchestrator for shopping session.
    
    Args:
        session: Shopping session to orchestrate
        confirmation_handler: Optional handler for user confirmations
        max_parallel_items: Maximum items to process in parallel (default: 2 for grocery shopping)
        graphql_client: Optional HEB GraphQL client for cart operations
        
    Returns:
        Configured WorkflowOrchestrator instance
    """
    print(f"🏭 [WORKFLOW] Creating orchestrator with {max_parallel_items} max parallel items")
    
    # Pass graphql_client directly to orchestrator
    return WorkflowOrchestrator(session, confirmation_handler, max_parallel_items, graphql_client)