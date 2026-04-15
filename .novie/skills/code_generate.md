# Code Generation

## When to Use
When an architecture design document exists and the next step is to produce
a working codebase that implements the designed system.

## Input
- Architecture design document (from Architect Agent)
- PRD (from PM Agent) — for acceptance criteria and feature scope
- Campaign memory decisions and patterns — MUST be reflected in code choices

## Process Guidelines

1. **Analyse Inputs** — Read the architecture document and PRD thoroughly:
   - Identify the technology stack, component boundaries, and data model
   - Note any explicit implementation patterns from campaign memory
   - Extract acceptance criteria that the code must satisfy

2. **Synthesize Coding Prompt** — Create a single, comprehensive prompt that:
   - Describes the project structure to scaffold
   - Lists all components to implement with their responsibilities
   - Specifies the tech stack and key dependencies
   - Includes the data model schema
   - References API contracts from the architecture doc

3. **Drive Coding Agent** — Execute the coding prompt via Claude Code or Codex:
   - First turn: full project scaffold + core implementation
   - Subsequent turns: iterate on remaining components, fix issues
   - Monitor progress between turns

4. **Collect Results** — After coding completes:
   - List all generated files
   - Capture git diff summary
   - Note any PR URL if created
   - Summarize what was implemented vs. what remains

## Delivery Checklist
- [ ] Project scaffolded with correct directory structure
- [ ] Core components implemented per architecture document
- [ ] Data model matches architecture specification
- [ ] API endpoints implemented per architecture contracts
- [ ] Dependencies defined (package.json / requirements.txt / Cargo.toml etc.)
- [ ] Basic configuration and environment setup included

## Output Format
Return a structured summary containing:
- List of implemented components
- File tree of the generated project
- Git diff summary (additions/deletions)
- PR URL (if applicable)
- Any remaining items that need manual attention
