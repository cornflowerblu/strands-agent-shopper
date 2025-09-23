---
inclusion: always
---

# Documentation Standards & Maintenance

## Documentation Update Requirements

After completing any significant task or implementation:

- **README.md**: Update with new features, usage examples, and installation changes
- **Steering files**: Update `.kiro/steering/` files with architectural changes, new patterns, or tech stack updates
- **Code documentation**: Ensure docstrings follow Google/NumPy style for all public functions and classes
- **Example files**: Update `examples/` directory with relevant usage patterns
- **Spec fils**: Update `specs/` directory with relevant requirements changes and design updates

## Documentation Style Guide

### Code Documentation

- Use comprehensive docstrings for all public functions, classes, and modules
- Include parameter types, return types, and example usage
- Document exceptions that may be raised
- Use type hints consistently throughout the codebase

### Markdown Standards

- Use clear, descriptive headings with proper hierarchy
- Include code blocks with appropriate language tags
- Provide working examples that can be copy-pasted
- Use bullet points for lists, numbered lists for sequential steps

### JSON Schema Documentation

- Document all Pydantic models with field descriptions
- Provide complete example JSON files in `examples/`
- Include validation rules and constraints
- Document enum values and their meanings

## File-Specific Documentation Rules

### README.md

- Keep installation instructions current and tested
- Include quick start examples
- Document authentication requirements clearly
- Maintain feature list with current capabilities

### API Documentation

- Document all agent tools with `@tool` decorator
- Include parameter descriptions and examples
- Document expected return formats
- Provide error handling examples

### Example Files

- Ensure all examples are functional and tested
- Include both minimal and comprehensive examples
- Document the purpose of each example file
- Keep examples synchronized with current schema
