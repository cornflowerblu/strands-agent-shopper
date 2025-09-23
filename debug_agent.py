#!/usr/bin/env python3
"""Debug script to check agent methods."""

try:
    from heb_shopping_agent.agent import HEBShoppingAgent
    
    # Create agent instance
    agent = HEBShoppingAgent()
    print("✅ Agent created successfully")
    
    # Register workflow tools
    result = agent.register_workflow_tools()
    print(f"Workflow tools registration: {result}")
    
    # Check if method exists
    print("\nAgent methods containing 'workflow':")
    workflow_methods = [method for method in dir(agent) if 'workflow' in method.lower()]
    for method in workflow_methods:
        print(f"  - {method}")
    
    # Check if create_workflow_orchestrator exists
    if hasattr(agent, 'create_workflow_orchestrator'):
        print("\n✅ create_workflow_orchestrator method exists")
        print(f"Method type: {type(getattr(agent, 'create_workflow_orchestrator'))}")
    else:
        print("\n❌ create_workflow_orchestrator method NOT found")
        
    # List all methods starting with 'create'
    print("\nMethods starting with 'create':")
    create_methods = [method for method in dir(agent) if method.startswith('create')]
    for method in create_methods:
        print(f"  - {method}")
        
    # Check tools list if available
    if hasattr(agent, 'agent') and hasattr(agent.agent, 'tools'):
        print(f"\nAgent has {len(agent.agent.tools)} tools")
        tool_names = []
        for tool in agent.agent.tools:
            if hasattr(tool, '__name__'):
                tool_names.append(tool.__name__)
            elif hasattr(tool, 'func') and hasattr(tool.func, '__name__'):
                tool_names.append(tool.func.__name__)
        
        workflow_tools = [name for name in tool_names if 'workflow' in name.lower()]
        print(f"Workflow tools: {workflow_tools}")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()